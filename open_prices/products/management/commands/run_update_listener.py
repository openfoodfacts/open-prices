import datetime
import time
from typing import Any, cast

from django.conf import settings
from django.core.management.base import BaseCommand
from openfoodfacts import Flavor
from openfoodfacts.redis import ProductUpdateEvent, get_redis_client
from openfoodfacts.redis import UpdateListener as BaseUpdateListener
from openfoodfacts.utils import get_logger
from redis import Redis

from open_prices.products.tasks import process_delete, process_update

logger = get_logger()

StreamBatch = list[tuple[str, dict[str, Any]]]
XReadResponse = list[tuple[str, StreamBatch]]


class UpdateListener(BaseUpdateListener):
    def __init__(
        self,
        redis_client: Redis,
        redis_latest_id_key: str,
        product_updates_stream_name: str = "product_updates",
        ocr_ready_stream_name: str = "ocr_ready",
        redis_bulk_latest_id_key: str | None = None,
        product_updates_bulk_stream_name: str | None = None,
        batch_size: int = 100,
        bulk_batch_size: int = 100,
        block_ms: int = 0,
    ) -> None:
        super().__init__(
            redis_client=redis_client,
            redis_latest_id_key=redis_latest_id_key,
            product_updates_stream_name=product_updates_stream_name,
            ocr_ready_stream_name=ocr_ready_stream_name,
        )
        self.redis_bulk_latest_id_key = (
            redis_bulk_latest_id_key
            if redis_bulk_latest_id_key is not None
            else f"{redis_latest_id_key}:bulk"
        )
        self.product_updates_bulk_stream_name = (
            product_updates_bulk_stream_name
            if product_updates_bulk_stream_name is not None
            else f"{product_updates_stream_name}:bulk"
        )
        self.batch_size = batch_size
        self.bulk_batch_size = bulk_batch_size
        self.block_ms = block_ms

    def _get_latest_id(self, latest_id_key: str, stream_name: str) -> str:
        # Capture a concrete stream tail ID once at startup instead of "$",
        # and persist it so deferred messages survive a listener restart.
        latest_id = self.redis_client.get(latest_id_key)
        while not latest_id:
            tail = cast(
                StreamBatch | None,
                self.redis_client.xrevrange(stream_name, count=1),
            )
            tail_id = tail[0][0] if tail else "0-0"
            start_id = tail_id.decode() if isinstance(tail_id, bytes) else str(tail_id)
            if self.redis_client.set(latest_id_key, start_id, nx=latest_id is None):
                logger.info(
                    "No latest ID found for %s, starting %s at %s",
                    latest_id_key,
                    stream_name,
                    start_id,
                )
                return start_id
            latest_id = self.redis_client.get(latest_id_key)

        latest_id_str = (
            latest_id.decode() if isinstance(latest_id, bytes) else str(latest_id)
        )
        ms_part = latest_id_str.split("-")[0]
        if ms_part.isdigit():
            logger.info(
                "Latest ID processed for %s: %s (datetime: %s)",
                latest_id_key,
                latest_id_str,
                datetime.datetime.fromtimestamp(int(ms_part) / 1000),
            )
        else:
            logger.info("Latest ID processed for %s: %s", latest_id_key, latest_id_str)
        return latest_id_str

    def _parse_product_update_event(
        self, stream_name: str, timestamp_id: str, item: dict[str, Any]
    ) -> ProductUpdateEvent:
        timestamp = int(timestamp_id.split("-")[0])
        return ProductUpdateEvent(
            id=timestamp_id,
            stream=stream_name,
            timestamp=timestamp,  # type: ignore[arg-type]
            code=item["code"],
            flavor=item["flavor"],
            user_id=item["user_id"],
            action=item["action"],
            comment=item["comment"],
            product_type=item["product_type"],
            diffs=item.get("diffs"),
        )

    def _process_stream_batch(
        self, stream_name: str, batch: StreamBatch, latest_id_key: str
    ) -> str:
        for timestamp_id, item in batch:
            try:
                event = self._parse_product_update_event(
                    stream_name, timestamp_id, item
                )
                self.process_redis_update(event)
            except Exception:
                logger.exception(
                    "Could not process %s entry %s", stream_name, timestamp_id
                )
            self.redis_client.set(latest_id_key, timestamp_id)
        return batch[-1][0]

    def _process_next_batch(self, latest_ids: dict[str, str]) -> None:
        primary_stream = self.product_updates_stream_name
        bulk_stream = self.product_updates_bulk_stream_name

        # Always drain normal product_updates before reading bulk updates.
        primary_response = cast(
            XReadResponse | None,
            self.redis_client.xread(
                streams={primary_stream: latest_ids[primary_stream]},
                count=self.batch_size,
            ),
        )
        if primary_response:
            _, batch = primary_response[0]
            latest_ids[primary_stream] = self._process_stream_batch(
                primary_stream, batch, self.redis_latest_id_key
            )
            return

        if bulk_stream:
            bulk_response = cast(
                XReadResponse | None,
                self.redis_client.xread(
                    streams={bulk_stream: latest_ids[bulk_stream]},
                    count=self.bulk_batch_size,
                ),
            )
            if bulk_response:
                _, batch = bulk_response[0]
                latest_ids[bulk_stream] = self._process_stream_batch(
                    bulk_stream, batch, self.redis_bulk_latest_id_key
                )
                return

        # Both streams are drained: wait for a new event on either stream.
        streams: dict[bytes | str | memoryview, int | bytes | str | memoryview] = {
            primary_stream: latest_ids[primary_stream]
        }
        if bulk_stream:
            streams[bulk_stream] = latest_ids[bulk_stream]

        response = cast(
            XReadResponse | None,
            self.redis_client.xread(
                streams=streams,
                block=self.block_ms,
                count=self.batch_size,
            ),
        )
        if not response:
            return

        # If both streams returned events on wakeup, process only primary first
        # so bulk remains pending until primary drains.
        for stream_name, batch in response:
            if stream_name == primary_stream:
                latest_ids[primary_stream] = self._process_stream_batch(
                    primary_stream, batch, self.redis_latest_id_key
                )
                return

        for stream_name, batch in response:
            if stream_name == bulk_stream:
                batch_prefix = batch[: self.bulk_batch_size]
                if batch_prefix:
                    latest_ids[bulk_stream] = self._process_stream_batch(
                        bulk_stream, batch_prefix, self.redis_bulk_latest_id_key
                    )
                return

    def run(self) -> None:
        logger.info("Starting update listener daemon")
        logger.info("Redis client: %s", self.redis_client)
        logger.info("Pinging client...")
        self.redis_client.ping()
        logger.info("Connection successful")

        latest_ids = {
            self.product_updates_stream_name: self._get_latest_id(
                self.redis_latest_id_key, self.product_updates_stream_name
            ),
        }
        if self.product_updates_bulk_stream_name:
            latest_ids[self.product_updates_bulk_stream_name] = self._get_latest_id(
                self.redis_bulk_latest_id_key,
                self.product_updates_bulk_stream_name,
            )

        while True:
            self._process_next_batch(latest_ids)

    def process_redis_update(self, redis_update: ProductUpdateEvent):
        logger.debug("New update: %s", redis_update)

        if redis_update.product_type == "food":
            flavor = Flavor.off
        elif redis_update.product_type == "beauty":
            flavor = Flavor.obf
        elif redis_update.product_type == "petfood":
            flavor = Flavor.opff
        elif redis_update.product_type == "product":
            flavor = Flavor.opf
        else:
            raise ValueError(
                f"no Flavor matched for product_type {redis_update.product_type}"
            )
        if redis_update.action == "deleted":
            logger.info("Product %s has been deleted", redis_update.code)
            process_delete(redis_update.code, flavor)
        elif redis_update.action in ("created", "updated"):
            now = datetime.datetime.now(datetime.UTC)
            # Often, we receive information through Redis before the info is
            # available through the Product Opener API. We wait 2s to avoid
            # getting out-of-date info.
            if now - redis_update.timestamp < datetime.timedelta(seconds=2):
                logger.debug(
                    "Product %s has been updated less than 2s ago, sleeping 2s before processing",
                    redis_update.code,
                )
                time.sleep(2)
            process_update(redis_update.code, flavor)


class Command(BaseCommand):
    help = """Run a daemon that listens to product updates from Open Food Facts from a Redis stream."""

    def handle(self, *args, **options) -> None:  # type: ignore
        self.stdout.write("Launching the update listener...")

        if settings.ENABLE_REDIS_UPDATES is False:
            self.stdout.write("Redis updates are disabled, waiting forever...")

            while True:
                time.sleep(60)

        redis_client = get_redis_client(
            host=settings.REDIS_HOST, port=settings.REDIS_PORT
        )
        listener = UpdateListener(
            redis_client=redis_client,
            redis_latest_id_key=settings.REDIS_LATEST_ID_KEY,
            product_updates_stream_name=settings.REDIS_PRODUCT_UPDATES_STREAM_NAME,
            redis_bulk_latest_id_key=settings.REDIS_BULK_LATEST_ID_KEY,
            product_updates_bulk_stream_name=settings.REDIS_PRODUCT_UPDATES_BULK_STREAM_NAME,
        )
        listener.run()
