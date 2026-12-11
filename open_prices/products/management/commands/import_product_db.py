import argparse

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from openfoodfacts import Flavor

from open_prices.common.openfoodfacts import import_product_db

# the flavors with a public data dump (not off-pro)
FLAVORS = [Flavor.off, Flavor.obf, Flavor.opff, Flavor.opf]
FLAVOR_ALL = "all"
# order of a full resync: the small flavors first, OFF (& its obsolete dump) last
# (flavor, obsolete)
FLAVOR_ALL_IMPORTS = [
    (Flavor.opff, False),
    (Flavor.obf, False),
    (Flavor.opf, False),
    (Flavor.off, False),
    (Flavor.off, True),
]


class Command(BaseCommand):
    help = """
    Import (create & update) the products from the Open Food Facts JSONL data dumps.
    By default, the dumps are streamed (no disk space needed).
    Note: in production, the products are kept in sync with the Redis stream
    (see run_update_listener): use this command for full resyncs
    (e.g. after adding a new Product field).
    """

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--flavor",
            choices=[flavor.value for flavor in FLAVORS] + [FLAVOR_ALL],
            default=Flavor.off.value,
            help=f"The flavor to import, or '{FLAVOR_ALL}' (all the flavors, including the OFF obsolete dump). Default: off.",  # noqa
        )
        parser.add_argument(
            "--obsolete",
            action="store_true",
            help="Import the obsolete dump instead (only for the OFF flavor).",
        )
        parser.add_argument(
            "--force-update",
            action="store_true",
            help="Update the products even if they have not been modified since the last sync.",  # noqa
        )
        parser.add_argument(
            "--batch-size",
            type=int,
            default=1000,
            help="The number of products to create/update per batch. Default: 1000.",
        )
        parser.add_argument(
            "--download",
            action="store_true",
            help="Download the dumps first (cached in ~/.cache/openfoodfacts/datasets), instead of streaming them.",  # noqa
        )
        parser.add_argument(
            "--vacuum",
            action="store_true",
            help="Run VACUUM ANALYZE on the products table at the end (after a full resync).",  # noqa
        )

    def handle(self, *args, **options) -> None:  # type: ignore
        flavor = options["flavor"]
        obsolete = options["obsolete"]
        if obsolete and flavor != Flavor.off.value:
            raise CommandError("--obsolete is only available for the OFF flavor")
        if options["batch_size"] < 1:
            raise CommandError("--batch-size must be positive")

        if flavor == FLAVOR_ALL:
            imports = FLAVOR_ALL_IMPORTS
        else:
            imports = [(Flavor(flavor), obsolete)]

        for import_flavor, import_obsolete in imports:
            result = import_product_db(
                flavor=import_flavor,
                obsolete=import_obsolete,
                force_update=options["force_update"],
                batch_size=options["batch_size"],
                stream=not options["download"],
            )
            self.stdout.write(
                f"{import_flavor.value}{' (obsolete)' if import_obsolete else ''}: "
                f"{result['added']} added, {result['updated']} updated"
            )

        if options["vacuum"]:
            self.stdout.write("Running VACUUM ANALYZE on the products table...")
            with connection.cursor() as cursor:
                cursor.execute("VACUUM ANALYZE products")
            self.stdout.write("VACUUM ANALYZE done")
