# Changelog

## [1.128.0](https://github.com/openfoodfacts/open-prices/compare/v1.127.0...v1.128.0) (2027-01-02)


### Features

* **Proofs:** API: upload: convert JPEG & PNG images to WebP (without their metadata) ([#1825](https://github.com/openfoodfacts/open-prices/issues/1825)) ([c163deb](https://github.com/openfoodfacts/open-prices/commit/c163deb22248d1514d1437454c6c0bdced855097))
* **Proofs:** API: upload: convert WebP images too (nothing is stored as received) ([#1834](https://github.com/openfoodfacts/open-prices/issues/1834)) ([9e70bd0](https://github.com/openfoodfacts/open-prices/commit/9e70bd07208454f51da5f7098d939141ac8a1a87))
* **Proofs:** command to convert the existing JPEG & PNG images to WebP ([#1827](https://github.com/openfoodfacts/open-prices/issues/1827)) ([3bec135](https://github.com/openfoodfacts/open-prices/commit/3bec1357483e295f29a792e5bdb17ce6a2a7ce43))


### Bug Fixes

* **Proofs:** ML: send images to Gemini without compressing them again ([#1822](https://github.com/openfoodfacts/open-prices/issues/1822)) ([c5cf3a3](https://github.com/openfoodfacts/open-prices/commit/c5cf3a3551bfd05a903f239ef11ed724d6293584))

## [1.127.0](https://github.com/openfoodfacts/open-prices/compare/v1.126.1...v1.127.0) (2026-12-29)


### Features

* **Proofs:** API: upload: accept HEIC/HEIF & AVIF images, converted to WebP ([#1810](https://github.com/openfoodfacts/open-prices/issues/1810)) ([a39177a](https://github.com/openfoodfacts/open-prices/commit/a39177abefb026d9e7364ac08ed9f30beb77058d))
* **Proofs:** API: upload: accept PDFs, converted to a single WebP image ([#1819](https://github.com/openfoodfacts/open-prices/issues/1819)) ([474d6a8](https://github.com/openfoodfacts/open-prices/commit/474d6a8bceb21e71834786e621e7c91babfa9fee))


### Bug Fixes

* **Products:** API: off-update: only forward the product fields of the web app form ([#1811](https://github.com/openfoodfacts/open-prices/issues/1811)) ([42710c8](https://github.com/openfoodfacts/open-prices/commit/42710c801e2e996907e5a4f23cd45d369c54cd32))
* **Proofs:** API: upload: limit the image size, and only store the file once the proof is valid ([#1818](https://github.com/openfoodfacts/open-prices/issues/1818)) ([5d16dbf](https://github.com/openfoodfacts/open-prices/commit/5d16dbfb64aa8bb83028d6a6d2200185a2ae9074))


### Documentation

* **AI:** add simplified overview diagrams to proof prediction flow ([#1820](https://github.com/openfoodfacts/open-prices/issues/1820)) ([3e5e3a6](https://github.com/openfoodfacts/open-prices/commit/3e5e3a66023218c6542b01a50bb0fc3ea9a52de0))
* **Proofs:** new page about proof upload & image files (formats, conversions, storage, duplicates) ([#1815](https://github.com/openfoodfacts/open-prices/issues/1815)) ([7c78783](https://github.com/openfoodfacts/open-prices/commit/7c78783f8d997c597867d2e79c6c7a765397a22f))

## [1.126.1](https://github.com/openfoodfacts/open-prices/compare/v1.126.0...v1.126.1) (2026-12-26)


### Bug Fixes

* **Price Tags:** API: exclude the price tags of draft proofs ([#1803](https://github.com/openfoodfacts/open-prices/issues/1803)) ([928e5e8](https://github.com/openfoodfacts/open-prices/commit/928e5e8b7a4992e614c82abb7f3003ea5b27dcc6))
* **Price Tags:** ML: add the missing check digit to Canadian barcodes ([#1794](https://github.com/openfoodfacts/open-prices/issues/1794)) ([7ef78f3](https://github.com/openfoodfacts/open-prices/commit/7ef78f3eeefa5102b8947e6d9e45e482449df1bd))
* **Proofs:** API: upload: also remove the thumbnail of duplicates ([#1808](https://github.com/openfoodfacts/open-prices/issues/1808)) ([9680999](https://github.com/openfoodfacts/open-prices/commit/96809996a731b08ad13bedf05e1db0c1f2cb82ac))
* **Proofs:** API: upload: only accept images, take the type from the file content ([#1807](https://github.com/openfoodfacts/open-prices/issues/1807)) ([c59fb86](https://github.com/openfoodfacts/open-prices/commit/c59fb86b0c7dda17310642acc39fefa0de12e3c2))
* **Receipt Items:** API: exclude the receipt items of draft proofs ([#1804](https://github.com/openfoodfacts/open-prices/issues/1804)) ([9db421f](https://github.com/openfoodfacts/open-prices/commit/9db421f66860e85ce682ae376a4f0672086a23a7))


### Technical

* **Challenges:** API: remove categories_full & labels_full from the list ([#1797](https://github.com/openfoodfacts/open-prices/issues/1797)) ([422ff24](https://github.com/openfoodfacts/open-prices/commit/422ff240513c5d2f4c47b8deeea5c42b6306996f))
* **Challenges:** Price matching: single source of truth (queryset) & fewer queries ([#1798](https://github.com/openfoodfacts/open-prices/issues/1798)) ([b994f25](https://github.com/openfoodfacts/open-prices/commit/b994f25d9b619017490f1b4804e9907a70623fa3))
* **Prices:** challenge tags: add them with history, without Price.save() ([#1802](https://github.com/openfoodfacts/open-prices/issues/1802)) ([4ffcedd](https://github.com/openfoodfacts/open-prices/commit/4ffceddc4e85fc92288a6c93b4bb53d9e5d64ab9))
* **Proofs:** challenge tags: add them with history, without Proof.save() ([#1800](https://github.com/openfoodfacts/open-prices/issues/1800)) ([1aeb521](https://github.com/openfoodfacts/open-prices/commit/1aeb52109d5a453c88283f68e49ffea12c2d70e9))

## [1.126.0](https://github.com/openfoodfacts/open-prices/compare/v1.125.0...v1.126.0) (2026-12-21)


### Features

* **Cache:** show the cache entries in the admin (read-only, deletable) ([#1785](https://github.com/openfoodfacts/open-prices/issues/1785)) ([026566b](https://github.com/openfoodfacts/open-prices/commit/026566b3b392983904ada7fd9be74d64182ea168))
* **Cache:** store the cache in the database (shared by all the workers) ([#1784](https://github.com/openfoodfacts/open-prices/issues/1784)) ([f190ef5](https://github.com/openfoodfacts/open-prices/commit/f190ef583f1671bd09108f08b54c2262b63fcdbc))
* **Stats:** new /stats/today endpoint with the live counts of the day ([#1783](https://github.com/openfoodfacts/open-prices/issues/1783)) ([d991ff9](https://github.com/openfoodfacts/open-prices/commit/d991ff9de187be7ae37fa6d6ebe92145b884a3e8))


### Bug Fixes

* **Proofs:** API: accept owner_consumption=false on community proofs ([#1718](https://github.com/openfoodfacts/open-prices/issues/1718)) ([79023ba](https://github.com/openfoodfacts/open-prices/commit/79023baae75fc2aad5b516ae4c3eb60e6006c966))


### Documentation

* **API:** document the rate limits ([#1766](https://github.com/openfoodfacts/open-prices/issues/1766)) ([931419c](https://github.com/openfoodfacts/open-prices/commit/931419cf283ce0970d4ae024cd006d0e69b2e67c))
* **Proofs:** API: help_text on type-specific fields (receipt_*, ready_for_price_tag_validation, owner_consumption) ([#1787](https://github.com/openfoodfacts/open-prices/issues/1787)) ([eabb594](https://github.com/openfoodfacts/open-prices/commit/eabb5943c023ecff23ae9c4e59ca02d009895064))


### Technical

* **Proofs:** API: remove the unused process-with-gemini endpoint ([#1788](https://github.com/openfoodfacts/open-prices/issues/1788)) ([9d1fee2](https://github.com/openfoodfacts/open-prices/commit/9d1fee24c47f6d2ad3ea424e2282b0f1ef26464d))

## [1.125.0](https://github.com/openfoodfacts/open-prices/compare/v1.124.1...v1.125.0) (2026-12-20)


### Features

* **API:** remove the DRF throttling, rate limiting is done on scaleway-proxy ([#1765](https://github.com/openfoodfacts/open-prices/issues/1765)) ([e4a1378](https://github.com/openfoodfacts/open-prices/commit/e4a1378199191589e2d0243a8f0886a7d6e77f1e))
* **Locations:** add created__gte & created__lte filters ([#1768](https://github.com/openfoodfacts/open-prices/issues/1768)) ([56b2ad2](https://github.com/openfoodfacts/open-prices/commit/56b2ad20e4bcfb48362a3cfe5075308d61a77ac4))
* **Users:** add created__gte & created__lte filters ([#1769](https://github.com/openfoodfacts/open-prices/issues/1769)) ([b359a1c](https://github.com/openfoodfacts/open-prices/commit/b359a1c5347c404cd00faf4fbd283beddba4fe15))


### Technical

* **deps:** group GitHub Actions dependabot PRs ([#1764](https://github.com/openfoodfacts/open-prices/issues/1764)) ([ed0673c](https://github.com/openfoodfacts/open-prices/commit/ed0673c8820ff06f2d23c582be2f8407fb1ba15b))
* **Prices, Locations, Users:** add an index on created ([#1767](https://github.com/openfoodfacts/open-prices/issues/1767)) ([3117813](https://github.com/openfoodfacts/open-prices/commit/3117813ec1720ab5342bfdfe8bc91bc423e976bc))
* remove empty www/robots.txt, now served by the frontend ([#1750](https://github.com/openfoodfacts/open-prices/issues/1750)) ([d40d50b](https://github.com/openfoodfacts/open-prices/commit/d40d50b974f89f8a114006bc13ec158054804040))

## [1.124.1](https://github.com/openfoodfacts/open-prices/compare/v1.124.0...v1.124.1) (2026-12-16)


### Technical

* **Auto Author Assign:** replace pull_request_target with the pull_request + workflow_run pattern ([#1743](https://github.com/openfoodfacts/open-prices/issues/1743)) ([a0e32af](https://github.com/openfoodfacts/open-prices/commit/a0e32af34da1f396e1894d795d19ba2058d3ac39))
* **Challenges:** API: prefetch the locations to avoid one query per challenge ([#1752](https://github.com/openfoodfacts/open-prices/issues/1752)) ([5947622](https://github.com/openfoodfacts/open-prices/commit/5947622f2912e49f376fc2c9fcf84d4e65cf56bc))
* **Labeler:** replace pull_request_target with the pull_request + workflow_run pattern ([#1742](https://github.com/openfoodfacts/open-prices/issues/1742)) ([8a53fec](https://github.com/openfoodfacts/open-prices/commit/8a53fec0ccb90510d8141ff9760887241e1f13fa))
* **Locations:** replace the old SQLAlchemy indexes (ix_*) with a Django-declared index ([#1759](https://github.com/openfoodfacts/open-prices/issues/1759)) ([db5e518](https://github.com/openfoodfacts/open-prices/commit/db5e5181d919dd0be1e9d179134117a0f94eb478))
* **Prices:** add the missing foreign key indexes on prices (location, product, proof) ([#1753](https://github.com/openfoodfacts/open-prices/issues/1753)) ([f028cbe](https://github.com/openfoodfacts/open-prices/commit/f028cbe3b3365da36699c393a384d9e137daa51e))
* **Prices:** replace the old SQLAlchemy indexes (ix_*) with Django-declared indexes ([#1756](https://github.com/openfoodfacts/open-prices/issues/1756)) ([033a469](https://github.com/openfoodfacts/open-prices/commit/033a469a4429cbac32ef1f03660301d9296477c0))
* **Products:** drop the old SQLAlchemy indexes (ix_*), with Django's unique constraint on code ([#1758](https://github.com/openfoodfacts/open-prices/issues/1758)) ([fa5f5ec](https://github.com/openfoodfacts/open-prices/commit/fa5f5ec23cb2cddaae12ea24550a7a70b8907165))
* **Proofs:** add the missing foreign key index on proofs (location) ([#1754](https://github.com/openfoodfacts/open-prices/issues/1754)) ([ccbf012](https://github.com/openfoodfacts/open-prices/commit/ccbf012101b768e255103080c0dd9545493dea80))
* **Proofs:** replace the old SQLAlchemy indexes (ix_*) with Django-declared indexes ([#1757](https://github.com/openfoodfacts/open-prices/issues/1757)) ([d9395a0](https://github.com/openfoodfacts/open-prices/commit/d9395a0ec3a356ce6aba7a4402a32517922cc964))
* remove filename.webp and move build_mkdocs.sh to scripts/ ([#1749](https://github.com/openfoodfacts/open-prices/issues/1749)) ([6a501a9](https://github.com/openfoodfacts/open-prices/commit/6a501a923620fba48f98410133af5fa39c019aab))
* **Users:** replace the old SQLAlchemy indexes (ix_*) on users & sessions with Django's indexes & unique constraint ([#1760](https://github.com/openfoodfacts/open-prices/issues/1760)) ([ffc9d3d](https://github.com/openfoodfacts/open-prices/commit/ffc9d3df0e6d5861e61802bc35a8c7814091a014))

## [1.124.0](https://github.com/openfoodfacts/open-prices/compare/v1.123.1...v1.124.0) (2026-12-15)


### Features

* **API:** rate limit anonymous requests per IP ([#1746](https://github.com/openfoodfacts/open-prices/issues/1746)) ([adad18c](https://github.com/openfoodfacts/open-prices/commit/adad18c3c4ef5483f74dd18bd606d8fbeb102d29))


### Bug Fixes

* **Proofs:** matching scripts: load the proof ids first instead of iterating a server-side cursor ([#1733](https://github.com/openfoodfacts/open-prices/issues/1733)) ([874ead8](https://github.com/openfoodfacts/open-prices/commit/874ead8685bd683e74b338aad7fda8aa20af50c1))


### Technical

* **Dependabot:** ignore Django 6.0 & 6.1 (wait for the 6.2 LTS) ([#1724](https://github.com/openfoodfacts/open-prices/issues/1724)) ([4453125](https://github.com/openfoodfacts/open-prices/commit/44531255a9767e92d74da966e2962c62f9c190cb))
* **Django:** add django.contrib.postgres to INSTALLED_APPS (required for ArrayField in Django 6) ([#1725](https://github.com/openfoodfacts/open-prices/issues/1725)) ([8f8d741](https://github.com/openfoodfacts/open-prices/commit/8f8d741e1bb18679c96805f6b6e54d33880fb8e3))
* **Prices:** add an index on product_code to speed up the product_code filter ([#1747](https://github.com/openfoodfacts/open-prices/issues/1747)) ([558e27d](https://github.com/openfoodfacts/open-prices/commit/558e27d2603b3f25ab1cb139f7bfdc22df93d740))
* **Products:** add an index on price_count to speed up the price_count filter & ordering ([#1745](https://github.com/openfoodfacts/open-prices/issues/1745)) ([1859c05](https://github.com/openfoodfacts/open-prices/commit/1859c05baa68eed6a1fdfe337a7d69dc153b1690))
* **Tasks:** Admin: Django Q schedules are read-only (defined in the code) ([#1720](https://github.com/openfoodfacts/open-prices/issues/1720)) ([b366f48](https://github.com/openfoodfacts/open-prices/commit/b366f48b5414e1d542dc7a185e7fa4c0d80a96df))
* **Tasks:** Admin: run a management command once (async with Django Q, output stored as the task result) ([#1721](https://github.com/openfoodfacts/open-prices/issues/1721)) ([e421e7a](https://github.com/openfoodfacts/open-prices/commit/e421e7a6c738858c384c45df05cab4073846e8c0))
* **Tasks:** convert the challenge, badge & export tasks to scheduled management commands (no more task functions) ([#1716](https://github.com/openfoodfacts/open-prices/issues/1716)) ([38d50fe](https://github.com/openfoodfacts/open-prices/commit/38d50fe9b344fb3962b53756af22a4320ca216ad))
* **Tasks:** convert the moderation & cleanup tasks to scheduled management commands ([#1715](https://github.com/openfoodfacts/open-prices/issues/1715)) ([1ebe0dc](https://github.com/openfoodfacts/open-prices/commit/1ebe0dcca7607c8494590f20a7d0aee85939ff7f))
* **Tasks:** convert the stats & count tasks to scheduled management commands ([#1714](https://github.com/openfoodfacts/open-prices/issues/1714)) ([9eaf049](https://github.com/openfoodfacts/open-prices/commit/9eaf049b5a6c4ac3bdfa43b6185d8d82d66d692a))
* **Tasks:** Proofs: schedule the matching & remove_duplicate_prices commands weekly (summary as the task result) ([#1734](https://github.com/openfoodfacts/open-prices/issues/1734)) ([92c38fb](https://github.com/openfoodfacts/open-prices/commit/92c38fbb891592a19fe79a48f6d50040a1b55e24))
* **Tasks:** schedule management commands with Django Q, starting with the import_product_db command (only if enabled in the settings) ([#1713](https://github.com/openfoodfacts/open-prices/issues/1713)) ([e0289ba](https://github.com/openfoodfacts/open-prices/commit/e0289ba079b3b5f159067b37b9b60133d759224c))
* **Tasks:** sync the scheduled commands with a sync_scheduled_commands command, run at each deploy (instead of on import) ([#1737](https://github.com/openfoodfacts/open-prices/issues/1737)) ([a7e70be](https://github.com/openfoodfacts/open-prices/commit/a7e70be05b7a067bf9bae623116be0e1b6593b7d))

## [1.123.1](https://github.com/openfoodfacts/open-prices/compare/v1.123.0...v1.123.1) (2026-12-13)


### Bug Fixes

* **Price tags:** matching script: skip already handled price tags, match per proof in memory, add --dry-run ([#1702](https://github.com/openfoodfacts/open-prices/issues/1702)) ([3fd07b7](https://github.com/openfoodfacts/open-prices/commit/3fd07b7c66fef8c558c3ceb0654882342e0f8add))
* **Products:** API: off-upload-image: raise the request body size limit to 10 MB (base64 images &gt; 2.5 MB were rejected) ([#1607](https://github.com/openfoodfacts/open-prices/issues/1607)) ([c078245](https://github.com/openfoodfacts/open-prices/commit/c078245a9e9b769f1bbda31b21802780a30c3327))
* **Proofs:** API: upload: return a 400 instead of a 500 when the image is invalid ([#1600](https://github.com/openfoodfacts/open-prices/issues/1600)) ([c1f5e3e](https://github.com/openfoodfacts/open-prices/commit/c1f5e3ea84030eae0ff7db9b413a3a761d29dbd6))
* **Receipt items:** matching script: skip already handled receipt items, match per proof in memory, add --dry-run ([#1703](https://github.com/openfoodfacts/open-prices/issues/1703)) ([3a6eefe](https://github.com/openfoodfacts/open-prices/commit/3a6eefe111b6cd3564e6fc21d7e99afaa8c5685a))
* **Receipt items:** validate the relationship rules (same proof for price & proof_prediction), status as IntegerField ([#1723](https://github.com/openfoodfacts/open-prices/issues/1723)) ([ee0ac6a](https://github.com/openfoodfacts/open-prices/commit/ee0ac6afa40b815131bb7379d906e4db3998588a))


### Documentation

* **Community:** new 'Ways to help' section, single place for the weekly meetings & 'What can I work on?' ([#1709](https://github.com/openfoodfacts/open-prices/issues/1709)) ([da98c0f](https://github.com/openfoodfacts/open-prices/commit/da98c0f5a7966157498453bfd91bffd846f8e1e1))
* **Contributing:** new 'Before you open a pull request' & 'AI usage' sections. Fix good first issues link ([#1708](https://github.com/openfoodfacts/open-prices/issues/1708)) ([6dbd20c](https://github.com/openfoodfacts/open-prices/commit/6dbd20c19038a7e010d45eedbfb86d658a2bab86))


### Technical

* **Admin:** prepare for Django 6: pass format_html args & opt into the https URLField default ([#1690](https://github.com/openfoodfacts/open-prices/issues/1690)) ([85345e0](https://github.com/openfoodfacts/open-prices/commit/85345e090751c58dc1f3b931f3499c3d4d6e7b49))
* **Products:** import_product_db: option to stream the data dumps (no disk space needed) & return the counts ([#1710](https://github.com/openfoodfacts/open-prices/issues/1710)) ([889bd8d](https://github.com/openfoodfacts/open-prices/commit/889bd8dfc0318a4da9a27ba2433af5918fdfed6a))
* **Products:** new import_product_db command (full resync from the data dumps, streamed by default) ([#1711](https://github.com/openfoodfacts/open-prices/issues/1711)) ([faa0f63](https://github.com/openfoodfacts/open-prices/commit/faa0f630d12182090d195efd69ee614fa9528386))
* upgrade Python from 3.11 to 3.12 ([#1692](https://github.com/openfoodfacts/open-prices/issues/1692)) ([f7ae139](https://github.com/openfoodfacts/open-prices/commit/f7ae139a4c4182e17bbb19237e9cd48c7f672531))

## [1.123.0](https://github.com/openfoodfacts/open-prices/compare/v1.122.0...v1.123.0) (2026-12-06)


### Features

* **Locations:** API: new filters by id (exact & in) and osm_brand (exact) ([#1637](https://github.com/openfoodfacts/open-prices/issues/1637)) ([7deaed3](https://github.com/openfoodfacts/open-prices/commit/7deaed35df670bddfea2308c587202ce1a9a794f))
* **ML:** Receipt predictions: schema 2.2: null for unknown values, new item_count field, higher image resolution for tall receipts ([#1640](https://github.com/openfoodfacts/open-prices/issues/1640)) ([d015edf](https://github.com/openfoodfacts/open-prices/commit/d015edf765a90ae8b44775d2615dd64147779b23))
* **Prices:** API: allow ordering by product id & proof_count ([#1688](https://github.com/openfoodfacts/open-prices/issues/1688)) ([7a89f27](https://github.com/openfoodfacts/open-prices/commit/7a89f27c3dd5de10eadf4643a821cee22df72a94))
* **Proofs:** new ready_for_llm_processing field (user choice): skip the LLM models (receipt extraction & anonymization, price tag extraction) ([#1648](https://github.com/openfoodfacts/open-prices/issues/1648)) ([cf4ea83](https://github.com/openfoodfacts/open-prices/commit/cf4ea83a415589391ed02f7d71dbc259b52ae945))
* **Proofs:** ready_for_llm_processing: also skip the price tag re-extraction (bounding box update) & the run_ml_models command ([#1649](https://github.com/openfoodfacts/open-prices/issues/1649)) ([b970475](https://github.com/openfoodfacts/open-prices/commit/b970475007de49cd7141ada01b650aa05bd2da54))
* **Proofs:** Receipt predictions: suggest locations (from the locations already used by the user) ([#1642](https://github.com/openfoodfacts/open-prices/issues/1642)) ([e7585f0](https://github.com/openfoodfacts/open-prices/commit/e7585f0094f56bacf5a8a32e0da0665a7f068260))


### Bug Fixes

* **Price Tags:** ML: also disable the price tag models with the ENABLE_ML_PREDICTIONS setting ([#1646](https://github.com/openfoodfacts/open-prices/issues/1646)) ([f7a46fe](https://github.com/openfoodfacts/open-prices/commit/f7a46fe255553b2060d5f8afaa791533b8df0cb0))


### Technical

* **Dependabot:** use the uv ecosystem at the repo root (instead of pip in /app) ([#1651](https://github.com/openfoodfacts/open-prices/issues/1651)) ([cc5d7ed](https://github.com/openfoodfacts/open-prices/commit/cc5d7ede2c9961d96629d72992054fe0c83897a1))
* **deps:** update dev dependencies (ruff 0.17, mypy 2, pre-commit 4, pydot 4…) & pre-commit hooks ([#1686](https://github.com/openfoodfacts/open-prices/issues/1686)) ([e3ac2f1](https://github.com/openfoodfacts/open-prices/commit/e3ac2f1f6bf3a4432eca67a886fb93e27787da0f))
* **deps:** update Django to 5.2.20 & djangorestframework to 3.18.3 ([#1681](https://github.com/openfoodfacts/open-prices/issues/1681)) ([cbc5ecc](https://github.com/openfoodfacts/open-prices/commit/cbc5ecc89508cb7325280dc9961e2c769fc7509d))
* **deps:** update Django-related packages (debug-toolbar, filter, q2, simple-history, solo, spectacular) ([#1682](https://github.com/openfoodfacts/open-prices/issues/1682)) ([061dc46](https://github.com/openfoodfacts/open-prices/commit/061dc46c100c955bbe1037c5ee0eadf3539bc669))
* **Factories:** avoid random unique collisions on Badge.name & User.user_id (flaky tests) ([#1685](https://github.com/openfoodfacts/open-prices/issues/1685)) ([daf85a7](https://github.com/openfoodfacts/open-prices/commit/daf85a774240ae6886b90a21ba4c5f99855395c5))
* **ML:** Receipt predictions: extract the product code lookup, check the prediction type. new Location.is_organic_only property ([#1639](https://github.com/openfoodfacts/open-prices/issues/1639)) ([781a149](https://github.com/openfoodfacts/open-prices/commit/781a149dfb6a74e1a4825870bb4de482cd04ab06))
* **Proofs:** ML: one post_save signal per proof model, drop the ml/__init__.py dispatcher ([#1644](https://github.com/openfoodfacts/open-prices/issues/1644)) ([ec74587](https://github.com/openfoodfacts/open-prices/commit/ec745875c8e66e365364de802fe231e69bca211e))
* **Proofs:** Receipts: create the receipt items of draft proofs once finalized (with their location) ([#1645](https://github.com/openfoodfacts/open-prices/issues/1645)) ([17489bb](https://github.com/openfoodfacts/open-prices/commit/17489bb3eab8b16c5543c6d60120dd2aca17f2c7))

## [1.122.0](https://github.com/openfoodfacts/open-prices/compare/v1.121.2...v1.122.0) (2026-12-04)


### Features

* **Challenges:** new brands filter ([#1630](https://github.com/openfoodfacts/open-prices/issues/1630)) ([9d23b2b](https://github.com/openfoodfacts/open-prices/commit/9d23b2baac3714a81bf848327e96036cda3ce2b3))
* **Challenges:** new labels filter ([#1629](https://github.com/openfoodfacts/open-prices/issues/1629)) ([93b1f21](https://github.com/openfoodfacts/open-prices/commit/93b1f2195d0abb4b10736b2ef592fe4bcf546c37))


### Bug Fixes

* **Products:** build_product_dict: decode the HTML entities stored by Product Opener (&quot;, &lt;, &gt;) ([#1636](https://github.com/openfoodfacts/open-prices/issues/1636)) ([1936925](https://github.com/openfoodfacts/open-prices/commit/1936925127c4a78cef4c7a9b04266b034c304bcf))
* **Products:** build_product_dict: remove NUL characters (rejected by PostgreSQL) ([#1617](https://github.com/openfoodfacts/open-prices/issues/1617)) ([d1fef5f](https://github.com/openfoodfacts/open-prices/commit/d1fef5f0902cc897a8771d5c8acfa8a96b216f59))
* **Products:** import_product_db: image_url with the new images schema of the dumps ([#1634](https://github.com/openfoodfacts/open-prices/issues/1634)) ([ec2cd1c](https://github.com/openfoodfacts/open-prices/commit/ec2cd1c08970561e09df15a9041f701f11d9e0e8))


### Technical

* add permissions to GitHub Actions (add to github projects) ([#1404](https://github.com/openfoodfacts/open-prices/issues/1404)) ([b933146](https://github.com/openfoodfacts/open-prices/commit/b9331465b1a05795794dce5aad1df00745afdfd1))
* replace pull_request_target with pull_request ([#1623](https://github.com/openfoodfacts/open-prices/issues/1623)) ([2008086](https://github.com/openfoodfacts/open-prices/commit/2008086a8e1495ee29936f24a678457d5eb90710))

## [1.121.2](https://github.com/openfoodfacts/open-prices/compare/v1.121.1...v1.121.2) (2026-11-27)


### Technical

* **Products:** import_product_db: look up the existing products per batch (instead of one query per product) ([#1613](https://github.com/openfoodfacts/open-prices/issues/1613)) ([3718fb0](https://github.com/openfoodfacts/open-prices/commit/3718fb05fa0414a46744ed86523a9c1ea4705dea))
* **Products:** import_product_db: upsert the existing products (instead of the slow bulk_update) ([#1612](https://github.com/openfoodfacts/open-prices/issues/1612)) ([cd41e4a](https://github.com/openfoodfacts/open-prices/commit/cd41e4abf1c1c55f048f2d139efba11441576938))

## [1.121.1](https://github.com/openfoodfacts/open-prices/compare/v1.121.0...v1.121.1) (2026-11-24)


### Bug Fixes

* **Products:** sync on the OFF API v3.5 (instead of v2) (fixes `ecoscore_grade` & `labels_tags`) ([#1610](https://github.com/openfoodfacts/open-prices/issues/1610)) ([93fd2b4](https://github.com/openfoodfacts/open-prices/commit/93fd2b4fbd4012b95b705057686a1d2650dd67fe))

## [1.121.0](https://github.com/openfoodfacts/open-prices/compare/v1.120.0...v1.121.0) (2026-11-24)


### Features

* **Prices:** API: new filter by product brand ([#1604](https://github.com/openfoodfacts/open-prices/issues/1604)) ([ffcfccf](https://github.com/openfoodfacts/open-prices/commit/ffcfccf73237d5e5ab948fbad6001d7e93c66e6b))
* **Prices:** API: new filter by product label ([#1605](https://github.com/openfoodfacts/open-prices/issues/1605)) ([76d5179](https://github.com/openfoodfacts/open-prices/commit/76d51799b46f542479d8b868b75258b2dfe7a95f))


### Bug Fixes

* **Products:** import_product_db: skip products from another flavor ([#1608](https://github.com/openfoodfacts/open-prices/issues/1608)) ([259ece6](https://github.com/openfoodfacts/open-prices/commit/259ece6cf56811f43c05907206acf34365922592))


### Technical

* **Github Actions:** use double quotes in the workflows ([#1596](https://github.com/openfoodfacts/open-prices/issues/1596)) ([6dc4dfb](https://github.com/openfoodfacts/open-prices/commit/6dc4dfb19d6b44c27a6f755b934844d3e019cd93))
* **Github Actions:** use official workflow lockfile (actions.lock) ([#1593](https://github.com/openfoodfacts/open-prices/issues/1593)) ([13a4f20](https://github.com/openfoodfacts/open-prices/commit/13a4f2015981be8a2750fec9fb648a3d876a5c62))
* **Github Actions:** verify the workflow lockfile ([#1594](https://github.com/openfoodfacts/open-prices/issues/1594)) ([49c522a](https://github.com/openfoodfacts/open-prices/commit/49c522a44c5934077051f368d65e02e6b4489a1b))
* **Labeler:** fix concurrency (group by PR number) ([#1597](https://github.com/openfoodfacts/open-prices/issues/1597)) ([28e8885](https://github.com/openfoodfacts/open-prices/commit/28e888530d201b83121a5df4e0390523e920b2d9))

## [1.120.0](https://github.com/openfoodfacts/open-prices/compare/v1.119.0...v1.120.0) (2026-11-23)


### Features

* **Locations:** API: new filter by country code ([#1582](https://github.com/openfoodfacts/open-prices/issues/1582)) ([d9f14ad](https://github.com/openfoodfacts/open-prices/commit/d9f14ad6b70d803a521b32425d77c0e085fed494))


### Bug Fixes

* **Admin:** Prices: fix proof_with_link target and display ([#1565](https://github.com/openfoodfacts/open-prices/issues/1565)) ([121d822](https://github.com/openfoodfacts/open-prices/commit/121d82253e34360a330a328b2f027681030723ef))
* **Moderation:** keep flags when their price or proof is deleted ([#1461](https://github.com/openfoodfacts/open-prices/issues/1461)) ([7760cb4](https://github.com/openfoodfacts/open-prices/commit/7760cb4a8b8aecaebb585a9e12a0b8c91f6bb609))
* **Products:** sync: also handle Redis `created` events ([#1590](https://github.com/openfoodfacts/open-prices/issues/1590)) ([096f370](https://github.com/openfoodfacts/open-prices/commit/096f37063df8e3a7afe599a6278c9c9505c3d186))
* **Products:** sync: reset the fields missing from the OxF product ([#1588](https://github.com/openfoodfacts/open-prices/issues/1588)) ([6446eb7](https://github.com/openfoodfacts/open-prices/commit/6446eb709a1aaf2a54402a95ce1701b91c19d83b))


### Documentation

* **Wiki:** move the remaining wiki content (Docker commands, OSM example queries, mobile app) to the docs ([#1592](https://github.com/openfoodfacts/open-prices/issues/1592)) ([07f7446](https://github.com/openfoodfacts/open-prices/commit/07f7446a03e8a59e3c7568ae4b2ad9193f28b8fe))


### Technical

* **Locations:** update_task: counts as with_*() queryset methods & bulk_update only changed locations ([#1530](https://github.com/openfoodfacts/open-prices/issues/1530)) ([af0ee79](https://github.com/openfoodfacts/open-prices/commit/af0ee7907d682b5e0179f1546fa1cfaae65c80d2))
* pin actions ([#1468](https://github.com/openfoodfacts/open-prices/issues/1468)) ([9ccf3e5](https://github.com/openfoodfacts/open-prices/commit/9ccf3e56dd17e7e811d2c4c3000ccab1dc58932b))
* **Products:** disable OxF sync now that we have Redis for all ([#887](https://github.com/openfoodfacts/open-prices/issues/887)) ([272ef01](https://github.com/openfoodfacts/open-prices/commit/272ef010b5eedde075123f9a319910a17aec4bfe))
* **Products:** sync: only request the needed fields from the OxF product API ([#1587](https://github.com/openfoodfacts/open-prices/issues/1587)) ([f424b09](https://github.com/openfoodfacts/open-prices/commit/f424b098409bce655a070b2ab0f2cbf1cdf85847))
* **Products:** update_task: counts as with_*() queryset methods & bulk_update only changed products ([#1529](https://github.com/openfoodfacts/open-prices/issues/1529)) ([69dc9ac](https://github.com/openfoodfacts/open-prices/commit/69dc9ac3cddf14c2e3dbd82642bd0762a3100f96))
* **Users:** update_task: counts as with_*() queryset methods & bulk_update only changed users ([#1531](https://github.com/openfoodfacts/open-prices/issues/1531)) ([8064c54](https://github.com/openfoodfacts/open-prices/commit/8064c542bf5ddee787270af2fce7a7fcdcf4b028))

## [1.119.0](https://github.com/openfoodfacts/open-prices/compare/v1.118.0...v1.119.0) (2026-11-22)


### Features

* **Prices:** API: new filter by location country code ([#1570](https://github.com/openfoodfacts/open-prices/issues/1570)) ([1a1f5c3](https://github.com/openfoodfacts/open-prices/commit/1a1f5c354717fcde9e880d938b9328f6b73e335d))
* **Proofs:** API: new filter by location country code ([#1571](https://github.com/openfoodfacts/open-prices/issues/1571)) ([c23199d](https://github.com/openfoodfacts/open-prices/commit/c23199d2b69c7d3cd485f2295f31a1bcec468ab8))


### Bug Fixes

* **API:** custom_exception_handler: return a 400 instead of a 500 on a ValidationError without field names ([#1574](https://github.com/openfoodfacts/open-prices/issues/1574)) ([9bfc5e9](https://github.com/openfoodfacts/open-prices/commit/9bfc5e9136b89ce2f6cfdeae6e642cfe253a8572))
* **Locations:** API: case-insensitive country code in list_osm_country_cities ([#1566](https://github.com/openfoodfacts/open-prices/issues/1566)) ([488ceb5](https://github.com/openfoodfacts/open-prices/commit/488ceb5890102a5db4a9fb544f5a96fb0f6f7bd6))
* **Locations:** API: compare: return a 400 instead of a 500 on an invalid date ([#1569](https://github.com/openfoodfacts/open-prices/issues/1569)) ([d4399f8](https://github.com/openfoodfacts/open-prices/commit/d4399f8e4f47339bf1ec216570c7dbdd383e8bf0))
* **Prices:** API: location name filter: replace the broken __contains with __like ([#1564](https://github.com/openfoodfacts/open-prices/issues/1564)) ([ae32d5d](https://github.com/openfoodfacts/open-prices/commit/ae32d5d2c0a27f91c59fcfd6911edd17ab7e04a8))
* **Products:** normalize product_language_code before sending it to OFF ([#1567](https://github.com/openfoodfacts/open-prices/issues/1567)) ([5790014](https://github.com/openfoodfacts/open-prices/commit/57900144568497e3e5f2107ba9e653e4d07070c9))


### Documentation

* **AGENTS:** PR conventions (title with a scope, small PRs, follow the PR template) ([#1575](https://github.com/openfoodfacts/open-prices/issues/1575)) ([e869d48](https://github.com/openfoodfacts/open-prices/commit/e869d4858399c735a3852bafa5807bf22784fe4f))


### Technical

* **Products:** validate the OFF actions payload with serializers ([#1580](https://github.com/openfoodfacts/open-prices/issues/1580)) ([6be2836](https://github.com/openfoodfacts/open-prices/commit/6be2836bcb2b60cd4d1d1f9c49e851d37ea61806))
* **Proofs:** API: price tag filters: use Meta.fields for the standard lookups ([#1577](https://github.com/openfoodfacts/open-prices/issues/1577)) ([6bba5bb](https://github.com/openfoodfacts/open-prices/commit/6bba5bb1ca82a0c351b41a53c230902ae558573a))
* **Proofs:** API: receipt item filters: use Meta.fields for the standard lookups ([#1578](https://github.com/openfoodfacts/open-prices/issues/1578)) ([58ff051](https://github.com/openfoodfacts/open-prices/commit/58ff05198ec51a0dd2bfc3d7f9d3228a273aa06f))

## [1.118.0](https://github.com/openfoodfacts/open-prices/compare/v1.117.0...v1.118.0) (2026-11-21)


### Features

* **Price tags:** API: new endpoint to create a price and link the price tag atomically ([#1547](https://github.com/openfoodfacts/open-prices/issues/1547)) ([756b9b0](https://github.com/openfoodfacts/open-prices/commit/756b9b029c34c4bfb7a795ebd714926c03f42950))


### Bug Fixes

* **Locations:** API: return the existing location on duplicate create instead of a 500 ([#1546](https://github.com/openfoodfacts/open-prices/issues/1546)) ([d63074d](https://github.com/openfoodfacts/open-prices/commit/d63074d722f9a47a2eaf1346071a640cb2f33ff0))
* **Locations:** normalize fields before validation, so the admin shows a form error instead of a 500 on a duplicate URL ([#1562](https://github.com/openfoodfacts/open-prices/issues/1562)) ([4709f70](https://github.com/openfoodfacts/open-prices/commit/4709f7039722ecf9898ccffc18867f37684ce3df))
* **Price tags:** API: also lock the price tag on update & delete ([#1552](https://github.com/openfoodfacts/open-prices/issues/1552)) ([4e13afb](https://github.com/openfoodfacts/open-prices/commit/4e13afbd8bd868897d0a09bc1250672ad1b2d467))
* **Price tags:** API: fetch the proof with the locked price tag (the get_queryset branch never applied) ([#1553](https://github.com/openfoodfacts/open-prices/issues/1553)) ([cf78298](https://github.com/openfoodfacts/open-prices/commit/cf78298fd08ed0f6853f0f09900eacadedd6807c))


### Documentation

* **GitHub:** add a PR template (includes LLM usage disclosure) ([#1550](https://github.com/openfoodfacts/open-prices/issues/1550)) ([faadf10](https://github.com/openfoodfacts/open-prices/commit/faadf10cb3226e94d8520746bf21692c89580258))
* **Topics:** OSM: update location creation, search & sync sections, with their limitations ([#1558](https://github.com/openfoodfacts/open-prices/issues/1558)) ([00e1126](https://github.com/openfoodfacts/open-prices/commit/00e1126b2a8a8d081b77acae02a5993647e6f5c3))


### Technical

* **CodeRabbit:** also review stacked PRs (any base branch) ([#1555](https://github.com/openfoodfacts/open-prices/issues/1555)) ([70ac281](https://github.com/openfoodfacts/open-prices/commit/70ac281de1d2bab9b74875179f1199ba72537405))
* **Locations:** API: look up the existing location before create, instead of catching the unique constraint error ([#1561](https://github.com/openfoodfacts/open-prices/issues/1561)) ([ae51a6e](https://github.com/openfoodfacts/open-prices/commit/ae51a6e2ca413b11c9bf00917714b4921c7b1877))

## [1.117.0](https://github.com/openfoodfacts/open-prices/compare/v1.116.0...v1.117.0) (2026-11-10)


### Features

* **Products:** API: add code__in filter to the products list ([#1542](https://github.com/openfoodfacts/open-prices/issues/1542)) ([a5926d6](https://github.com/openfoodfacts/open-prices/commit/a5926d6ac4676ca1d1671383a889944dd6cb11ef))


### Bug Fixes

* **Prices:** accept a date of tomorrow (1 day leniency, like proofs) ([#1537](https://github.com/openfoodfacts/open-prices/issues/1537)) ([81f5411](https://github.com/openfoodfacts/open-prices/commit/81f5411de1b0c09026af8c44c9b1d3e59a634420))
* **Proofs:** API: keep an online location when finalizing a draft proof ([#1473](https://github.com/openfoodfacts/open-prices/issues/1473)) ([7a2a56c](https://github.com/openfoodfacts/open-prices/commit/7a2a56cb3dd163753b0d94275fe08a213434372f))


### Technical

* **deps:** upgrade dependencies flagged by pip-audit ([#1544](https://github.com/openfoodfacts/open-prices/issues/1544)) ([ee54961](https://github.com/openfoodfacts/open-prices/commit/ee54961bf1aded834a3d36a62a769207b1588cee))

## [1.116.0](https://github.com/openfoodfacts/open-prices/compare/v1.115.0...v1.116.0) (2026-11-03)


### Features

* **Data:** new products.jsonl.gz export (only products with prices) ([#1517](https://github.com/openfoodfacts/open-prices/issues/1517)) ([1892863](https://github.com/openfoodfacts/open-prices/commit/1892863a20573848b66c72dbd26121e08d149bbc))
* **Locations:** new `tags` field, set manually from the admin ([#1513](https://github.com/openfoodfacts/open-prices/issues/1513)) ([01a2960](https://github.com/openfoodfacts/open-prices/commit/01a29604d047b53d88785dd6b164a88ee26cf71b))
* **Locations:** new API filters on tags (contains & not_contains) ([#1514](https://github.com/openfoodfacts/open-prices/issues/1514)) ([53f6a1d](https://github.com/openfoodfacts/open-prices/commit/53f6a1dd5de13e5145a6385ce13780e79781365a))


### Bug Fixes

* **Locations:** nearby: clamp the acos argument to avoid 'input is out of range' errors ([#1511](https://github.com/openfoodfacts/open-prices/issues/1511)) ([758bd2b](https://github.com/openfoodfacts/open-prices/commit/758bd2b9b486720d0cba93706aef1ced154dc69f))
* **Locations:** nearby: handle search areas that cross the antimeridian (±180° longitude) ([#1535](https://github.com/openfoodfacts/open-prices/issues/1535)) ([941ac1e](https://github.com/openfoodfacts/open-prices/commit/941ac1e8b1deb48be81bdd172830a9268c542e34))
* **Locations:** OSM fetch task: only save the OSM fields (avoid overwriting counts) ([#1519](https://github.com/openfoodfacts/open-prices/issues/1519)) ([cd77713](https://github.com/openfoodfacts/open-prices/commit/cd777137998df05ccc2644d9bfbeef2245310f87))
* **Products:** OFF fetch task: only save the OFF fields (avoid overwriting counts) ([#1518](https://github.com/openfoodfacts/open-prices/issues/1518)) ([a497d67](https://github.com/openfoodfacts/open-prices/commit/a497d677572059d537c98fc94bb5e9a9df963f44))
* **Products:** sync task: fix to_update_in_sync_task queryset (crashed on every existing product) ([#1527](https://github.com/openfoodfacts/open-prices/issues/1527)) ([00802dc](https://github.com/openfoodfacts/open-prices/commit/00802dcea0b65ec98a5dc19a4d3beb2a065f8c21))
* **Proofs:** set_missing_fields_from_prices: skip fields that are also empty on the prices ([#1526](https://github.com/openfoodfacts/open-prices/issues/1526)) ([c35299a](https://github.com/openfoodfacts/open-prices/commit/c35299af11c65c1aae4377f88dd955c844b7fbf7))
* **Tasks:** sync Django Q schedules with CRON_SCHEDULES (update crons, delete stale tasks) ([#1525](https://github.com/openfoodfacts/open-prices/issues/1525)) ([87a6fe8](https://github.com/openfoodfacts/open-prices/commit/87a6fe8853da769a67787e26a3e497dbda26eb39))


### Technical

* **Admin:** Locations: fieldsets, full width tags checkboxes & filter by tag ([#1516](https://github.com/openfoodfacts/open-prices/issues/1516)) ([50573fd](https://github.com/openfoodfacts/open-prices/commit/50573fdb4d1cb25b3ad5c4dffa660b888ce5f4cf))
* **Price Tags:** ML: extraction: move barcode post-processing in dedicated functions ([#1523](https://github.com/openfoodfacts/open-prices/issues/1523)) ([a7bf0f5](https://github.com/openfoodfacts/open-prices/commit/a7bf0f5a9ceb1aea97c292dd7d6acb1c27bc7db5))
* **Price Tags:** ML: remove batch extraction & PRICE_TAG_EXTRACTION_ASYNC_REQUESTS setting (not needed anymore) ([#1522](https://github.com/openfoodfacts/open-prices/issues/1522)) ([8d1fa6c](https://github.com/openfoodfacts/open-prices/commit/8d1fa6c14a4e9ada031e6535df80453fa295bed2))
* **Price Tags:** ML: run extraction on a single price tag ([#1521](https://github.com/openfoodfacts/open-prices/issues/1521)) ([f090007](https://github.com/openfoodfacts/open-prices/commit/f090007b342d5314e5578d9d438a666272463d1b))
* **Price Tags:** ML: run in post_save instead of proof-specific code (1 async task per price tag) ([#1353](https://github.com/openfoodfacts/open-prices/issues/1353)) ([eb44c07](https://github.com/openfoodfacts/open-prices/commit/eb44c07308625f6552419060a0324ef6d6d5ab3b))
* remove select_related & prefetch_related calls that have no effect (before values, count & update) ([#1533](https://github.com/openfoodfacts/open-prices/issues/1533)) ([53584e7](https://github.com/openfoodfacts/open-prices/commit/53584e7b41e3229fb3beba18045347b501da0a53))

## [1.115.0](https://github.com/openfoodfacts/open-prices/compare/v1.114.1...v1.115.0) (2026-11-01)


### Features

* **Price tags:** keep price_per `LITER` in the selected price (instead of converting it to `KILOGRAM`) ([#1509](https://github.com/openfoodfacts/open-prices/issues/1509)) ([3ebcfa6](https://github.com/openfoodfacts/open-prices/commit/3ebcfa6515eab182f17a8cb3706f2cd056d246fd))
* **Prices:** new price_per `LITER` value (for bulk products like milk, olive oil, soap, fuel...) ([#1508](https://github.com/openfoodfacts/open-prices/issues/1508)) ([3bdaa59](https://github.com/openfoodfacts/open-prices/commit/3bdaa59adbbfb5a9fb15bdcbf9a09d144305dec1))


### Bug Fixes

* **Prices:** reset duplicate_of when an edited price no longer matches ([#1460](https://github.com/openfoodfacts/open-prices/issues/1460)) ([bafc762](https://github.com/openfoodfacts/open-prices/commit/bafc7628626779660650cd73964ecc3c583ba206))
* **Proofs:** API: accept `location_id` when updating a proof ([#1476](https://github.com/openfoodfacts/open-prices/issues/1476)) ([bb64612](https://github.com/openfoodfacts/open-prices/commit/bb646127814b3e1f573e15a47b8531e9415d6f4d))


### Documentation

* **AI:** add a recap table of the ML models ([#1497](https://github.com/openfoodfacts/open-prices/issues/1497)) ([d618609](https://github.com/openfoodfacts/open-prices/commit/d618609049156ae4f732609cbb5b7bd8187110e6))
* **Data quality:** new page (validation, duplicate prices & proofs, links to moderation & history) ([#1495](https://github.com/openfoodfacts/open-prices/issues/1495)) ([89eb18e](https://github.com/openfoodfacts/open-prices/commit/89eb18ef41b9d2a198d439b7363f5fe96266df81))
* fix nested lists rendering (2-space indent) ([#1496](https://github.com/openfoodfacts/open-prices/issues/1496)) ([3f26d85](https://github.com/openfoodfacts/open-prices/commit/3f26d85e651044d6bd0635d7b3eb45e9694f640a))
* **Gamification:** document challenge config, status, tags & stats, and badges ([#1507](https://github.com/openfoodfacts/open-prices/issues/1507)) ([53d2928](https://github.com/openfoodfacts/open-prices/commit/53d2928daaf118672a74382209eb3118f2d3c3cd))


### Technical

* **CodeRabbit:** skip release-please PRs ([#1494](https://github.com/openfoodfacts/open-prices/issues/1494)) ([2674790](https://github.com/openfoodfacts/open-prices/commit/2674790c00e5405094b6cf9f7a02cdba4cdcf5b2))
* **Labeler:** auto-label docs topic pages (data quality, moderation, AI, gamification…) ([#1505](https://github.com/openfoodfacts/open-prices/issues/1505)) ([605acf7](https://github.com/openfoodfacts/open-prices/commit/605acf74db0acb1ad704f31099807aa05a43915e))
* **Tasks:** bump the update_price_category_tag_task frequency to weekly ([#1486](https://github.com/openfoodfacts/open-prices/issues/1486)) ([79e2a8b](https://github.com/openfoodfacts/open-prices/commit/79e2a8b130eb87fee282fdede03387c886e15d27))

## [1.114.1](https://github.com/openfoodfacts/open-prices/compare/v1.114.0...v1.114.1) (2026-10-18)


### Bug Fixes

* **API:** resolve Flag serializers OpenAPI schema warnings ([#1491](https://github.com/openfoodfacts/open-prices/issues/1491)) ([dfd09ec](https://github.com/openfoodfacts/open-prices/commit/dfd09ec90e099ae518b636179d3e316b68a7f1e3))
* **Moderation:** allow auth users to flag proofs and prices they do not own ([#1472](https://github.com/openfoodfacts/open-prices/issues/1472)) ([5b3fce6](https://github.com/openfoodfacts/open-prices/commit/5b3fce68c28f904a61e7af31ee705b5c497b4f5a))


### Documentation

* **Auth:** API: document `set_cookie` param & fix cookie name ([#1469](https://github.com/openfoodfacts/open-prices/issues/1469)) ([8934ab6](https://github.com/openfoodfacts/open-prices/commit/8934ab64751f624925254e065367de0c1c26ef8b))
* **History:** move history stuff to its own page ([#1487](https://github.com/openfoodfacts/open-prices/issues/1487)) ([5567c54](https://github.com/openfoodfacts/open-prices/commit/5567c5450650f8be161c3a89981cedc4844da797))
* **Moderation:** update content (flags, moderators, automated rules) ([#1488](https://github.com/openfoodfacts/open-prices/issues/1488)) ([5ad317f](https://github.com/openfoodfacts/open-prices/commit/5ad317f80c3f076821ed9415b861c7360d803c34))


### Technical

* **Docs:** API: fail on OpenAPI schema warnings ([#1492](https://github.com/openfoodfacts/open-prices/issues/1492)) ([e2f0089](https://github.com/openfoodfacts/open-prices/commit/e2f008932a08099a305dee76963abfd6c0f54944))
* **Labeler:** fix rules to match app folders & add Documentation, Location, Moderation ([#1490](https://github.com/openfoodfacts/open-prices/issues/1490)) ([9e08218](https://github.com/openfoodfacts/open-prices/commit/9e08218c6fb5427f4049c14de72418529569d1f7))
* **Tasks:** simplify comments ([#1484](https://github.com/openfoodfacts/open-prices/issues/1484)) ([b0b6f8b](https://github.com/openfoodfacts/open-prices/commit/b0b6f8b638a479a64b07d0f42fb624669cd26da3))

## [1.114.0](https://github.com/openfoodfacts/open-prices/compare/v1.113.0...v1.114.0) (2026-09-26)


### Features

* **Predictions:** set category price to organic if from a location with `organic:only` ([#1456](https://github.com/openfoodfacts/open-prices/issues/1456)) ([35b78ee](https://github.com/openfoodfacts/open-prices/commit/35b78eec728aa0af448133519e219f4f4591df92))


### Technical

* **Predictions:** tweak receipt LLM prompt (reduce category false-positives) ([#1458](https://github.com/openfoodfacts/open-prices/issues/1458)) ([11ed911](https://github.com/openfoodfacts/open-prices/commit/11ed9110e5427f85aba737b6c96d5fbbc55d2e73))

## [1.113.0](https://github.com/openfoodfacts/open-prices/compare/v1.112.0...v1.113.0) (2026-09-23)


### Features

* **Locations:** API: new filter by osm_tag_key & osm_tag_value (must be provided together) ([#1453](https://github.com/openfoodfacts/open-prices/issues/1453)) ([66ccff9](https://github.com/openfoodfacts/open-prices/commit/66ccff9d5ef48642f181a41d223b2ad45a492bb1))
* **Locations:** API: new filter by osm_type ([#1451](https://github.com/openfoodfacts/open-prices/issues/1451)) ([3cabde9](https://github.com/openfoodfacts/open-prices/commit/3cabde9096fbfc83421701b54635ff832d36d9d7))
* **Locations:** new `osm_tags` field + script to backfill + keep only organic, diet, cuisine & bulk_purchase ([#1450](https://github.com/openfoodfacts/open-prices/issues/1450)) ([1d16d25](https://github.com/openfoodfacts/open-prices/commit/1d16d251fdd5b0ad9129ad4e08f8b20c6e6c8a5f))

## [1.112.0](https://github.com/openfoodfacts/open-prices/compare/v1.111.0...v1.112.0) (2026-09-20)


### Features

* **Data:** script to easily import public data exports (for local development) ([#1443](https://github.com/openfoodfacts/open-prices/issues/1443)) ([86be4ff](https://github.com/openfoodfacts/open-prices/commit/86be4ff65fb6eee0603261ee8a167b4837b2b421))


### Bug Fixes

* **Challenges:** Stats: filter out online locations from city & country stats ([#1444](https://github.com/openfoodfacts/open-prices/issues/1444)) ([7c736e6](https://github.com/openfoodfacts/open-prices/commit/7c736e67076dd038b2da58527a7a4271732f4ed9))
* re-normalize price category tags when the taxonomy renames a canonical id ([#1426](https://github.com/openfoodfacts/open-prices/issues/1426)) ([ac171f1](https://github.com/openfoodfacts/open-prices/commit/ac171f11301a4d786fab4d58ad76191c3a9c3b06))


### Technical

* **Data:** move the public data export script to a dedicated file ([#1446](https://github.com/openfoodfacts/open-prices/issues/1446)) ([55de7ca](https://github.com/openfoodfacts/open-prices/commit/55de7ca945e6321624fddd0d57fc863e218de07e))
* **Tasks:** add 'group' tag & show more successful tasks in the admin ([#1447](https://github.com/openfoodfacts/open-prices/issues/1447)) ([35b4a49](https://github.com/openfoodfacts/open-prices/commit/35b4a4963e9c12024f115ab7a036bb7cf90b67b7))
* **Tests:** assertDictContainsSubset is deprecated ([2f0bf3f](https://github.com/openfoodfacts/open-prices/commit/2f0bf3f2e2d1575399428c343cb118f19a695b49))

## [1.111.0](https://github.com/openfoodfacts/open-prices/compare/v1.110.0...v1.111.0) (2026-09-19)


### Features

* **Challenges:** Add promo banner fields to model and admin ([#1440](https://github.com/openfoodfacts/open-prices/issues/1440)) ([619d1b6](https://github.com/openfoodfacts/open-prices/commit/619d1b65847ca846791f09cdeec8895bee3e3df3))


### Bug Fixes

* **Ml:** update stale hardcoded category taxonomy ids in RawCategory (ml) ([#1425](https://github.com/openfoodfacts/open-prices/issues/1425)) ([e5fe3bb](https://github.com/openfoodfacts/open-prices/commit/e5fe3bbd16a004b02ccfac30aa4cb8d2bab7e7f9))


### Technical

* **deps:** re-add `croniter`, needed by `django-q2` ([#1442](https://github.com/openfoodfacts/open-prices/issues/1442)) ([3de7848](https://github.com/openfoodfacts/open-prices/commit/3de7848ec239c689b5c84eaad839177c36f8f462))
* **Locations:** only create history entry for an OSM update (not on creation or backfill) ([#1439](https://github.com/openfoodfacts/open-prices/issues/1439)) ([c8a4da2](https://github.com/openfoodfacts/open-prices/commit/c8a4da2888658df60a0a0c6fe3ac10c7246334dd))

## [1.110.0](https://github.com/openfoodfacts/open-prices/compare/v1.109.0...v1.110.0) (2026-09-16)


### Features

* accepter et logguer l'en-tête X-User-Agent (alignement avec l'API Open Food Facts) ([#1418](https://github.com/openfoodfacts/open-prices/issues/1418)) ([b3c2ad2](https://github.com/openfoodfacts/open-prices/commit/b3c2ad24c6473122b65e22163f7a2f15bcdaf0a6))
* **Locations:** track changes in a history table ([#1436](https://github.com/openfoodfacts/open-prices/issues/1436)) ([eda5c46](https://github.com/openfoodfacts/open-prices/commit/eda5c46e6a8c7d4d2af4e7774de16ee8855adfed))


### Technical

* **deps:** add `pip-audit` to check which packages need updating (security-wise) ([#1431](https://github.com/openfoodfacts/open-prices/issues/1431)) ([f17b70c](https://github.com/openfoodfacts/open-prices/commit/f17b70c2a9b08406cf5c0bca6c3697c9ef52c13a))
* **deps:** remove some unused packages (pytest, pytest-cov, python-multipart...) ([#1438](https://github.com/openfoodfacts/open-prices/issues/1438)) ([52859aa](https://github.com/openfoodfacts/open-prices/commit/52859aac7f4d969b03bfe01306ec90a1188c68fd))
* **deps:** update django, djangorestframework, pyjwt, python-multipart, requests ([#1432](https://github.com/openfoodfacts/open-prices/issues/1432)) ([b4349b2](https://github.com/openfoodfacts/open-prices/commit/b4349b2b05bfb809d92cd71e5451c3ac1d2846bc))
* **Locations:** add a `osm_version_date` field ([#1429](https://github.com/openfoodfacts/open-prices/issues/1429)) ([449dade](https://github.com/openfoodfacts/open-prices/commit/449dade680911c81ac4109214eb07abc01165c34))
* **Locations:** exploration script to detect changes in OSM POI (path to versioning) ([#1021](https://github.com/openfoodfacts/open-prices/issues/1021)) ([a7e063a](https://github.com/openfoodfacts/open-prices/commit/a7e063a65c16aab9832cf3095e4c380a7260b52e))
* **Locations:** improve the exploration script to detect OSM changes: if minor change, update the location ([#1435](https://github.com/openfoodfacts/open-prices/issues/1435)) ([e970cfb](https://github.com/openfoodfacts/open-prices/commit/e970cfbf53fc7d09dc69a7f614ba693800e4ad4d))
* **Tests:** un-mute post_save signals for Location & Product ([#1437](https://github.com/openfoodfacts/open-prices/issues/1437)) ([6253142](https://github.com/openfoodfacts/open-prices/commit/6253142a39084e755eb7105a71ff2ea7cb7d38bc))

## [1.109.0](https://github.com/openfoodfacts/open-prices/compare/v1.108.1...v1.109.0) (2026-08-20)


### Features

* **Prices:** API: new geo filter (lat, lon & radius_km) ([#1419](https://github.com/openfoodfacts/open-prices/issues/1419)) ([8b447d2](https://github.com/openfoodfacts/open-prices/commit/8b447d28b636fd3ab3a9aed51390cc2f52a5df55))
* **Proofs:** Skip proof type prediction when no available Triton server ([#1347](https://github.com/openfoodfacts/open-prices/issues/1347)) ([4257581](https://github.com/openfoodfacts/open-prices/commit/42575810e80da19f767a42ea757708a4f79b8d87))


### Bug Fixes

* add permissions to top-issues GitHub Actions ([#1402](https://github.com/openfoodfacts/open-prices/issues/1402)) ([cac8502](https://github.com/openfoodfacts/open-prices/commit/cac8502802e88fcfee592a152be055c1b063e654))
* **API:** Price tags: prediction_count__lte filter was using price_count ([#1414](https://github.com/openfoodfacts/open-prices/issues/1414)) ([b27d4e0](https://github.com/openfoodfacts/open-prices/commit/b27d4e092036911f041f4741313ff0a21f30f65a))
* **CI:** Add permissions on quality-check Github Action ([#1405](https://github.com/openfoodfacts/open-prices/issues/1405)) ([e8b51c8](https://github.com/openfoodfacts/open-prices/commit/e8b51c8ae2791ff6f4a40ebc1f27d551c41e2a7d))
* **CI:** add permissions to 'semantic PRs' GitHub Action ([#1403](https://github.com/openfoodfacts/open-prices/issues/1403)) ([6b72738](https://github.com/openfoodfacts/open-prices/commit/6b727384b70ec33ace93071fa4abfd4ccbd805de))
* **ci:** add permissions to pre-commit Github Action ([#1408](https://github.com/openfoodfacts/open-prices/issues/1408)) ([18bfabd](https://github.com/openfoodfacts/open-prices/commit/18bfabd1917349b7274086bd54a0f14634eec3eb))


### Technical

* **Badges:** add new metric choices (to unlock the creation of new badges) ([#1423](https://github.com/openfoodfacts/open-prices/issues/1423)) ([e7b3b18](https://github.com/openfoodfacts/open-prices/commit/e7b3b18e9631d4c5abc07f3280f879a43afc17d9))
* **deps:** update pillow to 12.3.0 ([#1401](https://github.com/openfoodfacts/open-prices/issues/1401)) ([12e77bc](https://github.com/openfoodfacts/open-prices/commit/12e77bcff5bb467fa7392cb5587cfa191707a720))
* **Users:** new counts per proof_type & location_type_osm_city_count ([#1422](https://github.com/openfoodfacts/open-prices/issues/1422)) ([17eba2a](https://github.com/openfoodfacts/open-prices/commit/17eba2a023de6b82b6fe826b0c26953dffcc5243))

## [1.108.1](https://github.com/openfoodfacts/open-prices/compare/v1.108.0...v1.108.1) (2026-07-19)


### Technical

* **Badges:** API: add pagination and ordering on the user badges list endpoint ([#1392](https://github.com/openfoodfacts/open-prices/issues/1392)) ([4e65c88](https://github.com/openfoodfacts/open-prices/commit/4e65c88fa4a0baed4307a6b21c9fe7edb1fdea17))
* **Badges:** API: add pagination and ordering on the users list endpoint ([#1391](https://github.com/openfoodfacts/open-prices/issues/1391)) ([9b6013c](https://github.com/openfoodfacts/open-prices/commit/9b6013c5de197c302dd3aee73556b329f03784ef))
* **Locations:** API: always paginate the `/nearby` endpoint ([#1389](https://github.com/openfoodfacts/open-prices/issues/1389)) ([8b01651](https://github.com/openfoodfacts/open-prices/commit/8b01651a11b408b382ba910a0e36ef80e682ced1))
* **Tests:** API: add more tests on unknown objects (404) ([#1393](https://github.com/openfoodfacts/open-prices/issues/1393)) ([f74952b](https://github.com/openfoodfacts/open-prices/commit/f74952b17d502b6063d8a8b06df6a9b742419c57))

## [1.108.0](https://github.com/openfoodfacts/open-prices/compare/v1.107.0...v1.108.0) (2026-07-18)


### Features

* **Badges:** API: allow fetching a badge by id ([#1387](https://github.com/openfoodfacts/open-prices/issues/1387)) ([216792f](https://github.com/openfoodfacts/open-prices/commit/216792fcd6e14c1f339c87a4376ae2df5af8100b))
* **Badges:** API: endpoint to list users who achieved a specific badge ([#1388](https://github.com/openfoodfacts/open-prices/issues/1388)) ([ba8bd9d](https://github.com/openfoodfacts/open-prices/commit/ba8bd9d722a9e25f3f55fcd2b389c404a40b517e))


### Bug Fixes

* improve flag creation from price outliers ([#1382](https://github.com/openfoodfacts/open-prices/issues/1382)) ([a349d62](https://github.com/openfoodfacts/open-prices/commit/a349d6201d60d0ec0915a3c1633a0c36c84dcfbd))
* remove unreachable elif in barcode_fix_short_codes_from_usa ([#1376](https://github.com/openfoodfacts/open-prices/issues/1376)) ([088cf30](https://github.com/openfoodfacts/open-prices/commit/088cf309a29792a78ba73e95c6706f268a777c7a))


### Documentation

* add AGENTS.md for AI assistants ([#1386](https://github.com/openfoodfacts/open-prices/issues/1386)) ([d29daa5](https://github.com/openfoodfacts/open-prices/commit/d29daa5b16b714d45ee9152e953a6b3907bb2457))

## [1.107.0](https://github.com/openfoodfacts/open-prices/compare/v1.106.1...v1.107.0) (2026-07-09)


### Features

* add new route to anonymize receipt ([#1375](https://github.com/openfoodfacts/open-prices/issues/1375)) ([7f68dad](https://github.com/openfoodfacts/open-prices/commit/7f68dad3976d2094bb9f3205d38e16d1d4cf4ec8))
* **Badges:** API: endpoint to return the list of achievements for a given user ([#1366](https://github.com/openfoodfacts/open-prices/issues/1366)) ([a7d11b1](https://github.com/openfoodfacts/open-prices/commit/a7d11b15b14a715214f49216998c17bd735f0d17))
* **Badges:** API: endpoint to return the list of badges ([#1364](https://github.com/openfoodfacts/open-prices/issues/1364)) ([089a08a](https://github.com/openfoodfacts/open-prices/commit/089a08a2b53cfc21cca02c22957ca36c962ed418))
* **Badges:** new `Badge` table to store the underlying rules ([#1363](https://github.com/openfoodfacts/open-prices/issues/1363)) ([7d73092](https://github.com/openfoodfacts/open-prices/commit/7d730926b8bfb360e82db09792d6d0849d295a51))
* **Badges:** new `UserBadge` model to store achievements. Update every night ([#1365](https://github.com/openfoodfacts/open-prices/issues/1365)) ([daa019a](https://github.com/openfoodfacts/open-prices/commit/daa019ab394a96984c769f25d8db6482106de055))
* **Badges:** new TotalStats badge_count & badge_with_user_count fields ([#1379](https://github.com/openfoodfacts/open-prices/issues/1379)) ([aa13e20](https://github.com/openfoodfacts/open-prices/commit/aa13e2025c420043e34c0ce8f6ec0f3195722d5b))
* **Badges:** new User `badge_count` field. Updates just after badges are given ([#1378](https://github.com/openfoodfacts/open-prices/issues/1378)) ([51ec1ea](https://github.com/openfoodfacts/open-prices/commit/51ec1ea053960f6d2225a948ecfe625064a3cd0e))
* **Moderation:** create flags from price outliers ([#1381](https://github.com/openfoodfacts/open-prices/issues/1381)) ([cb15b1f](https://github.com/openfoodfacts/open-prices/commit/cb15b1f04e7d168dd0833861585eaf26ee39e21b))
* **Prices:** add outlier detection algorithm ([#1377](https://github.com/openfoodfacts/open-prices/issues/1377)) ([b8b110b](https://github.com/openfoodfacts/open-prices/commit/b8b110becb0bd4ff78871498cc566f1627d8bfc5))
* **Proofs:** add receipt anonymization ([#1358](https://github.com/openfoodfacts/open-prices/issues/1358)) ([066d321](https://github.com/openfoodfacts/open-prices/commit/066d32161097aa8b6564518758957fb4b0e76c74))


### Technical

* **Tasks:** move logic to model classmethods. so that they can be called elsewhere (e.g. tests) ([#1373](https://github.com/openfoodfacts/open-prices/issues/1373)) ([3810597](https://github.com/openfoodfacts/open-prices/commit/3810597b0a035d145f480e01391c7b3c7b19e482))
* **Tasks:** reorder CRON schedule (badge before total_stats) ([#1380](https://github.com/openfoodfacts/open-prices/issues/1380)) ([6755e0f](https://github.com/openfoodfacts/open-prices/commit/6755e0f1d45d4cf709633275a9e54cbb5906e50f))

## [1.106.1](https://github.com/openfoodfacts/open-prices/compare/v1.106.0...v1.106.1) (2026-06-20)


### Technical

* **API:** Proofs: add tags__not_contains filter for proofs & price tags ([#1359](https://github.com/openfoodfacts/open-prices/issues/1359)) ([e57d3fa](https://github.com/openfoodfacts/open-prices/commit/e57d3fabde6e39f0d385fd9b7c5340bc9adb5d1b))
* **API:** set the max page number queryable to 500 ([#1355](https://github.com/openfoodfacts/open-prices/issues/1355)) ([4fe2ff8](https://github.com/openfoodfacts/open-prices/commit/4fe2ff8318668eb18fd66b3ce0b425d8301a365d))
* **API:** use `contains` instead of `any` (remove our custom lookup) for Postgres ArrayFields filtering ([#1360](https://github.com/openfoodfacts/open-prices/issues/1360)) ([9b40173](https://github.com/openfoodfacts/open-prices/commit/9b4017358c3632f8f4f72554e79b15c1d65acfa2))

## [1.106.0](https://github.com/openfoodfacts/open-prices/compare/v1.105.0...v1.106.0) (2026-06-19)


### Features

* **Proofs:** launch ML tasks concurrently ([#1345](https://github.com/openfoodfacts/open-prices/issues/1345)) ([3d5d852](https://github.com/openfoodfacts/open-prices/commit/3d5d852a653c2523796a392692db4febeeb851a3))


### Bug Fixes

* **Admin:** Proofs: fix display of images (following [#1350](https://github.com/openfoodfacts/open-prices/issues/1350)) ([#1357](https://github.com/openfoodfacts/open-prices/issues/1357)) ([efa38d1](https://github.com/openfoodfacts/open-prices/commit/efa38d1de99b53318dd19914def00bda4949b7d8))
* correct OpenAPI spec for paginated endpoints ([#1336](https://github.com/openfoodfacts/open-prices/issues/1336)) ([729c900](https://github.com/openfoodfacts/open-prices/commit/729c9002d10ad85c9dd0b9a93bcc810d91cd584f))
* **Price Tags:** Predictions: run extraction even if they are classified as invalid ([#1354](https://github.com/openfoodfacts/open-prices/issues/1354)) ([efa3743](https://github.com/openfoodfacts/open-prices/commit/efa374333b52ac058cf767fc96be7f171fad23b3))
* typo ([#1342](https://github.com/openfoodfacts/open-prices/issues/1342)) ([060fd5a](https://github.com/openfoodfacts/open-prices/commit/060fd5a49c828bf3e5a644d9bc99b2828dbe86d7))
* typo ([#1343](https://github.com/openfoodfacts/open-prices/issues/1343)) ([682af72](https://github.com/openfoodfacts/open-prices/commit/682af72a17d502b60e513aedf767084926b1f2be))
* typo ([#1344](https://github.com/openfoodfacts/open-prices/issues/1344)) ([77daba8](https://github.com/openfoodfacts/open-prices/commit/77daba811180a85e79f874dd33e459d15afef16c))


### Documentation

* **Community:** add pages on Funding, Presentations & Project management ([#1330](https://github.com/openfoodfacts/open-prices/issues/1330)) ([328364b](https://github.com/openfoodfacts/open-prices/commit/328364b7fa88c7c0f8acc799858996b99876a99b))
* **Community:** update Weekly meetings (now 5PM on Jitsi) ([#1333](https://github.com/openfoodfacts/open-prices/issues/1333)) ([fa8b66a](https://github.com/openfoodfacts/open-prices/commit/fa8b66ad2ffd4bfc098d1c0c5d077b4972c2b6f4))
* **Guides:** add pages on Data & Reuses ([#1331](https://github.com/openfoodfacts/open-prices/issues/1331)) ([bd28b61](https://github.com/openfoodfacts/open-prices/commit/bd28b61bf2c6e3c7685a4d1c977c50989b28c0a6))


### Technical

* **Admin:** new ReadOnlyAdminMixin to simplify the code ([#1351](https://github.com/openfoodfacts/open-prices/issues/1351)) ([049d0fe](https://github.com/openfoodfacts/open-prices/commit/049d0feac7e0bde4850f44939c4a3c8471336f77))
* **Admin:** Proofs: display proof & price_tag thumb image. Display inlines programatically ([#1350](https://github.com/openfoodfacts/open-prices/issues/1350)) ([1360178](https://github.com/openfoodfacts/open-prices/commit/136017883e2260f8623e109e934fa91945e47a18))
* **Products:** new `force_update` param in sync task ([#1325](https://github.com/openfoodfacts/open-prices/issues/1325)) ([903c469](https://github.com/openfoodfacts/open-prices/commit/903c469effc7c63097e90d468d18a7cdb5cf1e1b))
* **Proofs:** Predictions: add RECEIPT_ANONYMIZATION type ([#1348](https://github.com/openfoodfacts/open-prices/issues/1348)) ([1c7073a](https://github.com/openfoodfacts/open-prices/commit/1c7073abd03d572430cf99ac676bf3c1c2cc5bba))
* **Proofs:** rename image_bytes_as_webp into convert_image ([#1349](https://github.com/openfoodfacts/open-prices/issues/1349)) ([4a79cfd](https://github.com/openfoodfacts/open-prices/commit/4a79cfdcfd477080953843e70e884f69674cdb52))

## [1.105.0](https://github.com/openfoodfacts/open-prices/compare/v1.104.2...v1.105.0) (2026-06-04)


### Features

* **Proofs:** API: new endpoint to upload (and edit) "draft" proofs ([#1292](https://github.com/openfoodfacts/open-prices/issues/1292)) ([ed9fd59](https://github.com/openfoodfacts/open-prices/commit/ed9fd59da05c98228c4039699331a1c37716e966))
* **Proofs:** new `draft` field (objects hidden by default) (objects deleted after 1h) ([#1326](https://github.com/openfoodfacts/open-prices/issues/1326)) ([f348b5a](https://github.com/openfoodfacts/open-prices/commit/f348b5a4772c29f9dfc02a4f6af5b08684eb3b6d))


### Bug Fixes

* **Price Tags:** fix properties and tags computation when multiple prediction ([#1328](https://github.com/openfoodfacts/open-prices/issues/1328)) ([dd8b0e2](https://github.com/openfoodfacts/open-prices/commit/dd8b0e2532b9b1a8b0890cc58eb3a5d489a0a8ab))


### Documentation

* **Topics:** AI subfolder + proof prediction flow diagram ([#1307](https://github.com/openfoodfacts/open-prices/issues/1307)) ([8f7fa40](https://github.com/openfoodfacts/open-prices/commit/8f7fa400fbc8116fb0803158838b7efdc7656f83))
* **Topics:** quick v1 with 5 pages (Core, OFF, OSM, Gamification, Moderation & Historisation) ([#1323](https://github.com/openfoodfacts/open-prices/issues/1323)) ([0ad8c29](https://github.com/openfoodfacts/open-prices/commit/0ad8c2948e6c9af90d5052bf214a3b2da83ae72b))


### Technical

* **deps:** update openfoodfacts-python to 5.1.0 ([#1329](https://github.com/openfoodfacts/open-prices/issues/1329)) ([d1f4388](https://github.com/openfoodfacts/open-prices/commit/d1f43881f7bc69618dad848a6dd69b18dbd8aecd))
* **deps:** upgrade ruff ([#1317](https://github.com/openfoodfacts/open-prices/issues/1317)) ([c028355](https://github.com/openfoodfacts/open-prices/commit/c0283552557ffe45709a093eea5a143d2acf8c2a))
* fix rust linter errors ([#1321](https://github.com/openfoodfacts/open-prices/issues/1321)) ([4d3d1ae](https://github.com/openfoodfacts/open-prices/commit/4d3d1aedeb97fe85fff1d75ac91eeec4603e6faf))
* **Permissions:** clarify read, write, object owner & moderator method names ([#1327](https://github.com/openfoodfacts/open-prices/issues/1327)) ([c17cc4b](https://github.com/openfoodfacts/open-prices/commit/c17cc4badaa6b180d3698ad37250fdc2d9cacf80))
* **Products:** move sync task queryset to the model. Reduce the number of SQL calls ([#1324](https://github.com/openfoodfacts/open-prices/issues/1324)) ([4518dbc](https://github.com/openfoodfacts/open-prices/commit/4518dbc82047578addf20b9dab464773ef91a2fe))

## [1.104.2](https://github.com/openfoodfacts/open-prices/compare/v1.104.1...v1.104.2) (2026-05-18)


### Bug Fixes

* improve error handling when fetching OFF product details ([#1318](https://github.com/openfoodfacts/open-prices/issues/1318)) ([920282a](https://github.com/openfoodfacts/open-prices/commit/920282a51a1b31589e45fa18aa86918e7dbe1599))

## [1.104.1](https://github.com/openfoodfacts/open-prices/compare/v1.104.0...v1.104.1) (2026-05-15)


### Technical

* **Release Please:** revert to using RELEASE_PLEASE_TOKEN instead of GITHUB_TOKEN (wasn't triggering deployements) ([#1315](https://github.com/openfoodfacts/open-prices/issues/1315)) ([8ab4c3d](https://github.com/openfoodfacts/open-prices/commit/8ab4c3dc02a427a9524e58b26d88f3b012d8d674))

## [1.104.0](https://github.com/openfoodfacts/open-prices/compare/v1.103.2...v1.104.0) (2026-05-15)


### Features

* **Locations:** new `/nearby` endpoint (based on lat, lon & radius) ([#1303](https://github.com/openfoodfacts/open-prices/issues/1303)) ([fb98246](https://github.com/openfoodfacts/open-prices/commit/fb98246afe31bc821f93a087ef6e84fe4d774b91))
* **Stats:** new product_created fields (total & per flavor) (filter on 'open-prices' creator) ([#1289](https://github.com/openfoodfacts/open-prices/issues/1289)) ([e029b32](https://github.com/openfoodfacts/open-prices/commit/e029b32353afce28d6f7dfc60e244b3ef052ee7d))


### Bug Fixes

* **Locations:** allow passing lat & lng as float or Decimal (and still be truncated) ([#1313](https://github.com/openfoodfacts/open-prices/issues/1313)) ([55e703e](https://github.com/openfoodfacts/open-prices/commit/55e703ed2bcbe3369d8e73ca000495ec4050eafd))


### Documentation

* new Topics section (empty) ([#1311](https://github.com/openfoodfacts/open-prices/issues/1311)) ([0b9b006](https://github.com/openfoodfacts/open-prices/commit/0b9b00654c6c9bcc8379ee4b3b688bc9d95f4c94))


### Technical

* **Release Please:** use GITHUB_TOKEN with permissions (instead of PAT token) ([#1314](https://github.com/openfoodfacts/open-prices/issues/1314)) ([1598b73](https://github.com/openfoodfacts/open-prices/commit/1598b73bfa027446ac6426506a6f2a558660d598))

## [1.103.2](https://github.com/openfoodfacts/open-prices/compare/v1.103.1...v1.103.2) (2026-05-14)


### Technical

* **ML Models:** improve script following new price tag classification model ([#1306](https://github.com/openfoodfacts/open-prices/issues/1306)) ([53ca798](https://github.com/openfoodfacts/open-prices/commit/53ca798ab9d6d40ec8de017bcfe20950e7477eea))
* **Price Tags:** ML: move classification action in a dedicated method. allow to call it for a specific id ([#1308](https://github.com/openfoodfacts/open-prices/issues/1308)) ([744255a](https://github.com/openfoodfacts/open-prices/commit/744255aca0abe17117452bd0a0b76eb9f63b10b8))
* **Price Tags:** ML: on manual price tag creation, also run classification. move the logic to a post_save signal ([#1310](https://github.com/openfoodfacts/open-prices/issues/1310)) ([9b9f0fd](https://github.com/openfoodfacts/open-prices/commit/9b9f0fdde5ad94aa0299ff8d6f5e1f8ef991b4d3))

## [1.103.1](https://github.com/openfoodfacts/open-prices/compare/v1.103.0...v1.103.1) (2026-05-10)


### Bug Fixes

* **Locations:** fix migration issue on unique constraint ([#1299](https://github.com/openfoodfacts/open-prices/issues/1299)) ([32775ec](https://github.com/openfoodfacts/open-prices/commit/32775eceea10326afaea1b1614306e839a43f997))

## [1.103.0](https://github.com/openfoodfacts/open-prices/compare/v1.102.0...v1.103.0) (2026-05-10)


### Features

* integrate price tag classification model ([#1284](https://github.com/openfoodfacts/open-prices/issues/1284)) ([3d18444](https://github.com/openfoodfacts/open-prices/commit/3d184446a45ddb49bc1ad7b4f44e4ce00efca0b1))
* **Locations:** new `osm_brand_logo_url` property. Return in the API. Link to openfoodfacts/brand-images ([#1296](https://github.com/openfoodfacts/open-prices/issues/1296)) ([8d05a8d](https://github.com/openfoodfacts/open-prices/commit/8d05a8d4f893063c130341ab75d5c4543b82e3e9))
* **Products:** new 'creator' field (synced with OFF) ([#1288](https://github.com/openfoodfacts/open-prices/issues/1288)) ([49a916e](https://github.com/openfoodfacts/open-prices/commit/49a916e68c3532f487712ca6da4df974c7b39b95))
* **Products:** new 'quantity' field (synced with OFF) ([#1114](https://github.com/openfoodfacts/open-prices/issues/1114)) ([50fb5c3](https://github.com/openfoodfacts/open-prices/commit/50fb5c3f22434168bccaf4b2d3d5351bc501556b))


### Bug Fixes

* **Tests:** lower case for consistency + fix output/ouput typo + assertIn when possible ([#1268](https://github.com/openfoodfacts/open-prices/issues/1268)) ([feef886](https://github.com/openfoodfacts/open-prices/commit/feef886472803826750d2e3ec20badc5310b4f32))


### Documentation

* move tutorials to subfolder. new dev subfolder with CONTRIBUTING & INSTALL. remove awesome-pages plugin to simplify configuration ([#1290](https://github.com/openfoodfacts/open-prices/issues/1290)) ([74f4de6](https://github.com/openfoodfacts/open-prices/commit/74f4de655e83b49665b371c400991774351ceb00))
* new API.md. rename 'Tutorials' to 'Guides' (diataxis) ([#1294](https://github.com/openfoodfacts/open-prices/issues/1294)) ([1abbe90](https://github.com/openfoodfacts/open-prices/commit/1abbe907c1e722e20fff619e8e7ae6421109de59))
* rename Dev to Community. Add pages on Weekly meetings, UX-UI, Github & Slack. simplify README ([#1295](https://github.com/openfoodfacts/open-prices/issues/1295)) ([b9ce51d](https://github.com/openfoodfacts/open-prices/commit/b9ce51d225389fde29f9812d39d0921c366542c1))
* symlink instead of duplicate CONTRIBUTING & INSTALL. Simplify setup. Add Contributors section ([#1293](https://github.com/openfoodfacts/open-prices/issues/1293)) ([3a05c4f](https://github.com/openfoodfacts/open-prices/commit/3a05c4faf88369b4c925db841058ebc39fc8e56f))
* update tutorials to add multiple prices (receipt & shelf) ([#1291](https://github.com/openfoodfacts/open-prices/issues/1291)) ([6117629](https://github.com/openfoodfacts/open-prices/commit/61176298443720dfc0bed41456b0718d1389898d))


### Technical

* **deps:** update Django to 5.2.14 ([#1298](https://github.com/openfoodfacts/open-prices/issues/1298)) ([47f189d](https://github.com/openfoodfacts/open-prices/commit/47f189d014361975f83cc134f5940143285ec498))
* **Release Please:** move `docs` to a dedicated Documentation section ([#1297](https://github.com/openfoodfacts/open-prices/issues/1297)) ([2d54e28](https://github.com/openfoodfacts/open-prices/commit/2d54e2862763540d8e6bb6c60dad6f9b9b2b7298))

## [1.102.0](https://github.com/openfoodfacts/open-prices/compare/v1.101.2...v1.102.0) (2026-04-16)


### Features

* **Challenges:** new categories_full field to store the full list of categories (parents + children) ([#1270](https://github.com/openfoodfacts/open-prices/issues/1270)) ([a566f16](https://github.com/openfoodfacts/open-prices/commit/a566f166e761033e0d1a85a89e1ef8d32c4dbaf5))
* **OpenFoodFacts:** new taxonomy helper method to get the full list of children from a parent list ([#1269](https://github.com/openfoodfacts/open-prices/issues/1269)) ([7486035](https://github.com/openfoodfacts/open-prices/commit/748603569e9abc0bd2c356e3555343c4cb39a6fa))


### Technical

* **Challenges:** improve daily update task to update categories_full & ignore past (completed) challenges ([#1275](https://github.com/openfoodfacts/open-prices/issues/1275)) ([8cc69f7](https://github.com/openfoodfacts/open-prices/commit/8cc69f79bf0a966b64e45a53234b2f23a3c57dc1))
* **Challenges:** match CATEGORY prices on categories_full (instead of categories) ([#1273](https://github.com/openfoodfacts/open-prices/issues/1273)) ([2c1a1a8](https://github.com/openfoodfacts/open-prices/commit/2c1a1a80aa66c454d5ea43c760bde7a157e1b609))
* **Challenges:** prettier admin display (fieldset, JSON & image formatting) ([#1274](https://github.com/openfoodfacts/open-prices/issues/1274)) ([4be58d9](https://github.com/openfoodfacts/open-prices/commit/4be58d91591b17de4f02758b20f0619c7fa16070))
* **deps:** pin Django-related package versions (so that dependabot opens PRs on new versions) ([#1278](https://github.com/openfoodfacts/open-prices/issues/1278)) ([d8171ff](https://github.com/openfoodfacts/open-prices/commit/d8171ffd7cd9aa5b26d2ef8f5f3b437876bdd69e))
* **Products:** move update task queryset to model ([#1276](https://github.com/openfoodfacts/open-prices/issues/1276)) ([63f4976](https://github.com/openfoodfacts/open-prices/commit/63f497642f398a405d2527a1f3163de744720c69))

## [1.101.2](https://github.com/openfoodfacts/open-prices/compare/v1.101.1...v1.101.2) (2026-04-08)


### Technical

* fix proxy jump on prod ([#1267](https://github.com/openfoodfacts/open-prices/issues/1267)) ([a9715c7](https://github.com/openfoodfacts/open-prices/commit/a9715c783cd5a3c0df59050076d357d6cf11b304))
* **Makefile:** Fix 2 spelling typos ([#1263](https://github.com/openfoodfacts/open-prices/issues/1263)) ([29adec6](https://github.com/openfoodfacts/open-prices/commit/29adec6262f3bd8a87878f6e5cfb9478b9c1ad28))

## [1.101.1](https://github.com/openfoodfacts/open-prices/compare/v1.101.0...v1.101.1) (2026-04-07)


### Technical

* migrate Open Prices from docker-prod to scaleway-docker-prod-2 ([e5f4001](https://github.com/openfoodfacts/open-prices/commit/e5f40015929e461a3c324524ed4f590be17f334b))

## [1.101.0](https://github.com/openfoodfacts/open-prices/compare/v1.100.0...v1.101.0) (2026-04-03)


### Features

* improve image preprocessing for ML models ([#1251](https://github.com/openfoodfacts/open-prices/issues/1251)) ([dd5b4b3](https://github.com/openfoodfacts/open-prices/commit/dd5b4b369a65fb84104640a012c89eaff62eb4c1))
* **Prices:** API: Filter on product source being null ([#1262](https://github.com/openfoodfacts/open-prices/issues/1262)) ([89934d2](https://github.com/openfoodfacts/open-prices/commit/89934d2d6bb5779fe96da5abf86dc5b63406b5c1))


### Bug Fixes

* **Auth:** Add UserAgent header to auth query ([#1254](https://github.com/openfoodfacts/open-prices/issues/1254)) ([9885f4c](https://github.com/openfoodfacts/open-prices/commit/9885f4cef60d49920108cbfab1d27b3217e2702e))


### Technical

* **docs:** Remove .env copy instruction from INSTALL.md ([#1238](https://github.com/openfoodfacts/open-prices/issues/1238)) ([c44231b](https://github.com/openfoodfacts/open-prices/commit/c44231b11b56d723ab09f527444e43f3536bb6b0))
* **docs:** update documentation to reflect manual env load ([#1248](https://github.com/openfoodfacts/open-prices/issues/1248)) ([c71b5bf](https://github.com/openfoodfacts/open-prices/commit/c71b5bfa70d5966b4bc4872c981c950f1ad9a3bc))
* **docs:** update INSTALL.md and CONTRIBUTING.md to reflect switch to uv ([#1239](https://github.com/openfoodfacts/open-prices/issues/1239)) ([8007c84](https://github.com/openfoodfacts/open-prices/commit/8007c84fcd8b10d58df2e4cea34a0572e824bf47))
* on deploy, remove django static content before copying it again (fixes admin css) ([#1256](https://github.com/openfoodfacts/open-prices/issues/1256)) ([4042cd6](https://github.com/openfoodfacts/open-prices/commit/4042cd6c6f1d58343d0ed89b86e226dcde236a36))
* on deploy, remove django static content before copying it again (fixes admin css) (fix) ([#1264](https://github.com/openfoodfacts/open-prices/issues/1264)) ([cad14f6](https://github.com/openfoodfacts/open-prices/commit/cad14f67d3f679695d72dc0029a4ef1b49d28356))
* **settings:** reflect environment default values in settings.py ([#1249](https://github.com/openfoodfacts/open-prices/issues/1249)) ([39c9d81](https://github.com/openfoodfacts/open-prices/commit/39c9d81f1dd8c3f9250bfa25b77bf8776838527e))
* **Tests:** homogenize API tests on list ordering & pagination ([#1252](https://github.com/openfoodfacts/open-prices/issues/1252)) ([ad4f9d9](https://github.com/openfoodfacts/open-prices/commit/ad4f9d909af6a259cad28411649df78fb7681e4c))

## [1.100.0](https://github.com/openfoodfacts/open-prices/compare/v1.99.0...v1.100.0) (2026-03-20)


### Features

* **Auth:** Support for keycloak tokens ([#1235](https://github.com/openfoodfacts/open-prices/issues/1235)) ([1c7f06b](https://github.com/openfoodfacts/open-prices/commit/1c7f06b2d787b29f409bb955f4959462e25ce9df))


### Bug Fixes

* **deploy:** Update Keycloak OIDC config URL to use HTTPS ([#1250](https://github.com/openfoodfacts/open-prices/issues/1250)) ([11d03d5](https://github.com/openfoodfacts/open-prices/commit/11d03d577fcdc641f463e233e792008e7cbb8798))
* timeout by adding index ([#1199](https://github.com/openfoodfacts/open-prices/issues/1199)) ([197802d](https://github.com/openfoodfacts/open-prices/commit/197802d9bf2738dd54b7f90ccc70be5b24c3b73e))


### Technical

* **docs:** Fixing a typo in docker/dev.yml  ([#1240](https://github.com/openfoodfacts/open-prices/issues/1240)) ([7e0c168](https://github.com/openfoodfacts/open-prices/commit/7e0c168a4587fbcd69e4282df16cf5083b7d824a))
* remove auto-label-merge-conflict action ([#1232](https://github.com/openfoodfacts/open-prices/issues/1232)) ([785fd60](https://github.com/openfoodfacts/open-prices/commit/785fd6080f285e6b20099c5322048dd3e8713cb1))

## [1.99.0](https://github.com/openfoodfacts/open-prices/compare/v1.98.0...v1.99.0) (2026-02-17)


### Features

* **Locations:** API: new cities endpoint that returns the list of cities for a given country code (ordered by name) ([#1226](https://github.com/openfoodfacts/open-prices/issues/1226)) ([61aaa2c](https://github.com/openfoodfacts/open-prices/commit/61aaa2c41a7094835927ed0a0b96fe97abd7dc6c))
* **Locations:** API: new endpoint to compare 2 locations (in a single SQL query) (with date & discount filters) ([#1227](https://github.com/openfoodfacts/open-prices/issues/1227)) ([fa5c111](https://github.com/openfoodfacts/open-prices/commit/fa5c11110bf0a8b42421c6b805114eb0b4645dd7))


### Technical

* **Currencies:** update list of available currencies (babel) ([#1222](https://github.com/openfoodfacts/open-prices/issues/1222)) ([0c9cccf](https://github.com/openfoodfacts/open-prices/commit/0c9cccf5273b0fd518ea0ee7dc0b8dcd8993097a))
* **Stats:** exclude None when counting distinct values ([#1217](https://github.com/openfoodfacts/open-prices/issues/1217)) ([1d64438](https://github.com/openfoodfacts/open-prices/commit/1d64438a063bbae230bd6549b3422cf177df8f29))
* switch from poetry to uv ([#1225](https://github.com/openfoodfacts/open-prices/issues/1225)) ([a175538](https://github.com/openfoodfacts/open-prices/commit/a175538ab968d7abbc3f7d9d6e48091a4f1acbcd))
* **Tests:** avoid running the test CI twice when opening a PR ([#1228](https://github.com/openfoodfacts/open-prices/issues/1228)) ([062d15b](https://github.com/openfoodfacts/open-prices/commit/062d15bd936fbfe69819e00555fa611115ef5ef9))
* update buildx version in container-build.yml workflow file ([#1230](https://github.com/openfoodfacts/open-prices/issues/1230)) ([c03b78f](https://github.com/openfoodfacts/open-prices/commit/c03b78fc6b074d649dbae687dc2408ad9e93ce0c))

## [1.98.0](https://github.com/openfoodfacts/open-prices/compare/v1.97.1...v1.98.0) (2026-02-06)


### Features

* approximate counting with pg_class.reltuples ([#1208](https://github.com/openfoodfacts/open-prices/issues/1208)) ([21c15bd](https://github.com/openfoodfacts/open-prices/commit/21c15bdb4b03a7cd877c3f656a683ce6d5ae516a))


### Bug Fixes

* decrease threshold for price tag detection to 0.1 ([#1216](https://github.com/openfoodfacts/open-prices/issues/1216)) ([8a252dd](https://github.com/openfoodfacts/open-prices/commit/8a252dda4e6c16ad3f103b83f4c43f7c997114ab))
* prevent foreign key violation for deleted proofs ([#1201](https://github.com/openfoodfacts/open-prices/issues/1201)) ([a0ad233](https://github.com/openfoodfacts/open-prices/commit/a0ad233a49b9683a86b129e3d2b8399fead533c0))


### Technical

* standardize repository checks ([#1200](https://github.com/openfoodfacts/open-prices/issues/1200)) ([141b85c](https://github.com/openfoodfacts/open-prices/commit/141b85cacfcd6030835aa4d308961bb9d8c3eabd))

## [1.97.1](https://github.com/openfoodfacts/open-prices/compare/v1.97.0...v1.97.1) (2026-02-04)


### Bug Fixes

* **ml:** fix bug in price tag detection post-processing ([#1214](https://github.com/openfoodfacts/open-prices/issues/1214)) ([c6301a3](https://github.com/openfoodfacts/open-prices/commit/c6301a3e82de6cfd614f6ad86e19267b4bae9eaa))
* **ML:** fix incorrect discount_type value for prices without discount ([#1213](https://github.com/openfoodfacts/open-prices/issues/1213)) ([03702c2](https://github.com/openfoodfacts/open-prices/commit/03702c2d44c9cebcf909f8ee53baf462cc94d99b))
* OSError when generating JPEG thumbnails from LA mode images ([#1198](https://github.com/openfoodfacts/open-prices/issues/1198)) ([0b0fb88](https://github.com/openfoodfacts/open-prices/commit/0b0fb888083cb360c8776e2aaebed3731648fc5d))
* ValueError when processing non-numeric barcodes in proof prediction ([#1211](https://github.com/openfoodfacts/open-prices/issues/1211)) ([84a5bbc](https://github.com/openfoodfacts/open-prices/commit/84a5bbc1f87c0e89c29aae913803fd8ab3bc047c))


### Technical

* also run test workflow on PRs coming from forks ([#1205](https://github.com/openfoodfacts/open-prices/issues/1205)) ([b973c2c](https://github.com/openfoodfacts/open-prices/commit/b973c2c66c96198a8415e36d613c7e4628d240b2))
* **deps:** upgrade Django to 5.2 ([#1194](https://github.com/openfoodfacts/open-prices/issues/1194)) ([954cc24](https://github.com/openfoodfacts/open-prices/commit/954cc24d5fb7a3fd2e8de4e1654a2acd18b2ba6a))

## [1.97.0](https://github.com/openfoodfacts/open-prices/compare/v1.96.0...v1.97.0) (2026-01-25)


### Features

* **Locations:** API: new /locations/osm/countries endpoints that returns the full list of countries (with location & price counts) ([#1195](https://github.com/openfoodfacts/open-prices/issues/1195)) ([159f6da](https://github.com/openfoodfacts/open-prices/commit/159f6da5a9844d90918d75be9f682de6c2686dd9))
* **Locations:** script to generate a list of countries (JSON, from the OFF taxonomy, enriched with OSM name) ([#1192](https://github.com/openfoodfacts/open-prices/issues/1192)) ([d19e764](https://github.com/openfoodfacts/open-prices/commit/d19e7644046e75d762c9b6c3790a21ce9f6eefde))
* **Prices:** add `duplicate_of` FK field ([#1184](https://github.com/openfoodfacts/open-prices/issues/1184)) ([2b86eae](https://github.com/openfoodfacts/open-prices/commit/2b86eae455dd11cf5ee9d8b274ef918f2450f2e9))
* **Prices:** API: add a filter on the new duplicate_of field ([#1204](https://github.com/openfoodfacts/open-prices/issues/1204)) ([17452f4](https://github.com/openfoodfacts/open-prices/commit/17452f44356c04c6b893078fc90d4dd20a6aadf9))


### Technical

* **Locations:** API: better document the osm url (type & id fields) ([#1189](https://github.com/openfoodfacts/open-prices/issues/1189)) ([57b8b81](https://github.com/openfoodfacts/open-prices/commit/57b8b8131df9095db40ef0d3e1768e4dd2bbd41a))
* **Locations:** API: cache the new osm countries response ([#1196](https://github.com/openfoodfacts/open-prices/issues/1196)) ([1517508](https://github.com/openfoodfacts/open-prices/commit/1517508e26ef9a7252bfb7cb0f05fe097572a041))
* run single unit tests with Q2_SYNC=True ([#1203](https://github.com/openfoodfacts/open-prices/issues/1203)) ([55d5f7c](https://github.com/openfoodfacts/open-prices/commit/55d5f7c97bc34592aedf9b5732f51d15e9519d2e))

## [1.96.0](https://github.com/openfoodfacts/open-prices/compare/v1.95.0...v1.96.0) (2026-01-13)


### Features

* improve receipt extraction ([#1185](https://github.com/openfoodfacts/open-prices/issues/1185)) ([a82f29e](https://github.com/openfoodfacts/open-prices/commit/a82f29ef1d738a891051711c917d0bd73c3b83b0))
* **PriceTags:** Allow filtering on proof location ([#1186](https://github.com/openfoodfacts/open-prices/issues/1186)) ([9d43301](https://github.com/openfoodfacts/open-prices/commit/9d4330190eefe7e9621aeb2cf978c97ed763315f))


### Bug Fixes

* **scheduler:** increase number of workers ([#1182](https://github.com/openfoodfacts/open-prices/issues/1182)) ([3e0d212](https://github.com/openfoodfacts/open-prices/commit/3e0d2120552b4e09c65d11962f4014cd79b4b0c2))
* **scheduler:** increase timeout for specific task ([#1181](https://github.com/openfoodfacts/open-prices/issues/1181)) ([ec28150](https://github.com/openfoodfacts/open-prices/commit/ec2815002a6230859375e16a3baca2dfc24ea346))


### Technical

* **Shop Import:** add config for Graoucoop prices ([#1179](https://github.com/openfoodfacts/open-prices/issues/1179)) ([f9b033c](https://github.com/openfoodfacts/open-prices/commit/f9b033c30bf434fbf95b9000f78ca0b7395bf396))

## [1.95.0](https://github.com/openfoodfacts/open-prices/compare/v1.94.1...v1.95.0) (2025-12-27)


### Features

* **ml:** upgrade to gemini-3-flash-preview ([#1169](https://github.com/openfoodfacts/open-prices/issues/1169)) ([bcc35ed](https://github.com/openfoodfacts/open-prices/commit/bcc35ed9932d9bf24b084d58acddd382e6a32589))
* **Prices:** API: New filter by location__type & product__source ([#1176](https://github.com/openfoodfacts/open-prices/issues/1176)) ([7419592](https://github.com/openfoodfacts/open-prices/commit/741959260d485aa5ec5e632d42bd2d17b3158a0f))
* **Proofs:** API: new filters by location (osm_id, osm_type, exact, in, type) ([#1175](https://github.com/openfoodfacts/open-prices/issues/1175)) ([07058ee](https://github.com/openfoodfacts/open-prices/commit/07058ee40df267251d2934e8977689f72c85a601))


### Bug Fixes

* **PriceTag:** actually store barcode normalization (post-ML) ([#1165](https://github.com/openfoodfacts/open-prices/issues/1165)) ([1cd29b3](https://github.com/openfoodfacts/open-prices/commit/1cd29b3b0135a3422cbe9592f3757ae46aa86c55))


### Technical

* **ML:** document previous GenAI model versions ([#1177](https://github.com/openfoodfacts/open-prices/issues/1177)) ([6adbc21](https://github.com/openfoodfacts/open-prices/commit/6adbc2124513cf98f0346365e575a63f74d380c0))
* **ml:** fix .env configuration ([#1171](https://github.com/openfoodfacts/open-prices/issues/1171)) ([aadd105](https://github.com/openfoodfacts/open-prices/commit/aadd105a1bf62241c3186b831e3e601be79ca6b0))
* **Proofs:** API: simplify filter definition. Add tests ([#1174](https://github.com/openfoodfacts/open-prices/issues/1174)) ([77003ca](https://github.com/openfoodfacts/open-prices/commit/77003ca448ccc4a12c1a8f8faf046f382f51ee1b))

## [1.94.1](https://github.com/openfoodfacts/open-prices/compare/v1.94.0...v1.94.1) (2025-12-22)


### Bug Fixes

* **ML:** close the genai.Client after using it ([#1163](https://github.com/openfoodfacts/open-prices/issues/1163)) ([1f6bbd9](https://github.com/openfoodfacts/open-prices/commit/1f6bbd9f84788600a0bbc522fa3c4bb71f378d2b))
* **Products:** API: normalize code before fetching corresponding product ([#1164](https://github.com/openfoodfacts/open-prices/issues/1164)) ([c262f17](https://github.com/openfoodfacts/open-prices/commit/c262f1714e1b947374aebce185deac170c22f8a4))

## [1.94.0](https://github.com/openfoodfacts/open-prices/compare/v1.93.0...v1.94.0) (2025-12-17)


### Features

* **Prices:** API: allow editing the product_code ([#1157](https://github.com/openfoodfacts/open-prices/issues/1157)) ([d2ae13c](https://github.com/openfoodfacts/open-prices/commit/d2ae13cee5252c1bb1f1144f1241240316a6f20c))
* **Prices:** API: allow filtering by multiple product_code, product_id, proof_id & location_id ([#1156](https://github.com/openfoodfacts/open-prices/issues/1156)) ([f36d66f](https://github.com/openfoodfacts/open-prices/commit/f36d66fbe3361ef2661a331b768824946b7d755f))
* **Proofs:** on create, increment location & user proof counts (and decrement on delete) ([#1158](https://github.com/openfoodfacts/open-prices/issues/1158)) ([9112127](https://github.com/openfoodfacts/open-prices/commit/911212764f17afa6f46945196e2ca1c41e4d349f))


### Bug Fixes

* **ML:** disable OCR extraction because we don't use it ([#1162](https://github.com/openfoodfacts/open-prices/issues/1162)) ([ed1dc0a](https://github.com/openfoodfacts/open-prices/commit/ed1dc0af3d0de7be6ac2c9af6bc8443405c6448d))


### Technical

* **API:** improve the Enum documentation (and avoid warnings) in the swagger ([#1155](https://github.com/openfoodfacts/open-prices/issues/1155)) ([e0b3f45](https://github.com/openfoodfacts/open-prices/commit/e0b3f450fe8ffda723f7080d051f37f30cf54e14))
* fixes following the switch to ruff in [#1150](https://github.com/openfoodfacts/open-prices/issues/1150) ([#1153](https://github.com/openfoodfacts/open-prices/issues/1153)) ([d33a8a8](https://github.com/openfoodfacts/open-prices/commit/d33a8a8ce3ffe4b0ad4633405cb6b51d79f8da1e))
* **Moderation:** API: group endpoints together (in the swagger) ([#1154](https://github.com/openfoodfacts/open-prices/issues/1154)) ([cacfeec](https://github.com/openfoodfacts/open-prices/commit/cacfeeca5bed528686ffd07f3770bcb5ddd03597))
* **Prices:** Small cleanup of the price_count increment/decrement logic post save/delete ([#1159](https://github.com/openfoodfacts/open-prices/issues/1159)) ([aaa241b](https://github.com/openfoodfacts/open-prices/commit/aaa241b5d600ff5cbdde61565c58a1fda399b52d))
* replace black, flake8 & isort with ruff ([#1150](https://github.com/openfoodfacts/open-prices/issues/1150)) ([79e90b9](https://github.com/openfoodfacts/open-prices/commit/79e90b91218436ffe8f4c5a19abd54a3b1d77d1a))

## [1.93.0](https://github.com/openfoodfacts/open-prices/compare/v1.92.1...v1.93.0) (2025-12-04)


### Features

* **Proofs:** create a cropped image of the price tag after DB instance creation ([#1138](https://github.com/openfoodfacts/open-prices/issues/1138)) ([89347e3](https://github.com/openfoodfacts/open-prices/commit/89347e395b9b23f63918262e087c42a45f1bd5cb))


### Technical

* **format:** reformat some files with black ([#1139](https://github.com/openfoodfacts/open-prices/issues/1139)) ([b5230c6](https://github.com/openfoodfacts/open-prices/commit/b5230c62e02103e40ec28a1695f61865bd03fb53))
* **Prices:** set labels_tags & origins_tags to None or empty list depending on price type. Add tests ([#1135](https://github.com/openfoodfacts/open-prices/issues/1135)) ([ef2a85e](https://github.com/openfoodfacts/open-prices/commit/ef2a85e978c05f8685cee0832d1758051e351bee))
* **Proofs:** API: return PriceTag cropped image_path ([#1143](https://github.com/openfoodfacts/open-prices/issues/1143)) ([ecf0ae9](https://github.com/openfoodfacts/open-prices/commit/ecf0ae989fc91d08a942262ab7fd4cd1ff395654))

## [1.92.1](https://github.com/openfoodfacts/open-prices/compare/v1.92.0...v1.92.1) (2025-11-23)


### Technical

* **Moderation:** auto-fix rules: take into account the frontend Price Validation renaming ([#1133](https://github.com/openfoodfacts/open-prices/issues/1133)) ([e162116](https://github.com/openfoodfacts/open-prices/commit/e162116cb35a8dfa03014317e207927d4a48eb7c))
* **OpenFoodFacts:** move Smoothie-specific utils to `openfoodfacts.py` ([#1117](https://github.com/openfoodfacts/open-prices/issues/1117)) ([7192df4](https://github.com/openfoodfacts/open-prices/commit/7192df45d8882d841f52bfeea7522a87f2f47a46))

## [1.92.0](https://github.com/openfoodfacts/open-prices/compare/v1.91.0...v1.92.0) (2025-11-22)


### Features

* improve price tag detection ([#1128](https://github.com/openfoodfacts/open-prices/issues/1128)) ([ada31cf](https://github.com/openfoodfacts/open-prices/commit/ada31cfe443e56b5389a6ce5bf859188ded54f5b))
* **Moderation:** allow moderators to edit flag's status field ([#1129](https://github.com/openfoodfacts/open-prices/issues/1129)) ([89ebb89](https://github.com/openfoodfacts/open-prices/commit/89ebb89cb27fb265af8f0e55ddc51d311d151008))
* **Moderation:** new endpoint to list all flags (restricted to moderators) ([#1123](https://github.com/openfoodfacts/open-prices/issues/1123)) ([84f8e69](https://github.com/openfoodfacts/open-prices/commit/84f8e690240e5b0d31bc8d182c26d5da93b4a0b4))


### Bug Fixes

* fix command in README for running anonymize_receipts ([#1126](https://github.com/openfoodfacts/open-prices/issues/1126)) ([dbbdd76](https://github.com/openfoodfacts/open-prices/commit/dbbdd765facfe87a9ddf80b751e9a2961b9baae0))
* use TypedDict from typing_extensions ([#1131](https://github.com/openfoodfacts/open-prices/issues/1131)) ([96b89f4](https://github.com/openfoodfacts/open-prices/commit/96b89f4db35378d26f1b5159db6c9365529d31b0))


### Technical

* **ml:** split open_prices.proofs.ml into submodules ([#1130](https://github.com/openfoodfacts/open-prices/issues/1130)) ([c45ffd3](https://github.com/openfoodfacts/open-prices/commit/c45ffd31ac461b98044dfce3479d852f62b17d0a))

## [1.91.0](https://github.com/openfoodfacts/open-prices/compare/v1.90.1...v1.91.0) (2025-11-15)


### Features

* **Moderation:** new Flag table to store upcoming issues ([#1115](https://github.com/openfoodfacts/open-prices/issues/1115)) ([c4c1d46](https://github.com/openfoodfacts/open-prices/commit/c4c1d46993763feb8dfea7cffc19c18c29c8b207))
* **Moderation:** Prices: new endpoint to add a Flag for a given price ([#1116](https://github.com/openfoodfacts/open-prices/issues/1116)) ([e06896e](https://github.com/openfoodfacts/open-prices/commit/e06896eb9dd68b10fbabf0995b239e0d88b6077f))
* **Moderation:** Proofs: new endpoint to add a Flag for a given proof ([#1120](https://github.com/openfoodfacts/open-prices/issues/1120)) ([fee667e](https://github.com/openfoodfacts/open-prices/commit/fee667ec039a1fe5e65c2aa53fa6a8db76bdb966))

## [1.90.1](https://github.com/openfoodfacts/open-prices/compare/v1.90.0...v1.90.1) (2025-11-10)


### Bug Fixes

* **Django:** only import debug_toolbar if DEBUG (following [#1106](https://github.com/openfoodfacts/open-prices/issues/1106)) ([#1109](https://github.com/openfoodfacts/open-prices/issues/1109)) ([479aa68](https://github.com/openfoodfacts/open-prices/commit/479aa6853ee1d0056aa009b60033fd2a9bb67e3c))
* set timeout properly for scheduled task ([#1102](https://github.com/openfoodfacts/open-prices/issues/1102)) ([c8d005c](https://github.com/openfoodfacts/open-prices/commit/c8d005cbd4792ac07a11b3c51c2c7f4eb214da64))


### Technical

* **deps:** Update dependencies ([#1106](https://github.com/openfoodfacts/open-prices/issues/1106)) ([f9c4cd3](https://github.com/openfoodfacts/open-prices/commit/f9c4cd3afbabbbb6687fbea50f706b83ea68b184))
* **deps:** Update dependencies (partial revert of [#1106](https://github.com/openfoodfacts/open-prices/issues/1106) to fix issues) ([#1107](https://github.com/openfoodfacts/open-prices/issues/1107)) ([fb63a44](https://github.com/openfoodfacts/open-prices/commit/fb63a446ad074d26cfe5b1ff3ea3ac83ba270ba8))
* **Github Actions:** Replace ubuntu-latest with ubuntu-slim in simple workflow runners ([#1105](https://github.com/openfoodfacts/open-prices/issues/1105)) ([ac8a60e](https://github.com/openfoodfacts/open-prices/commit/ac8a60e269f2cfebba3b0f95d787330296a628be))
* increase the number of workers from 2 to 4 ([#1113](https://github.com/openfoodfacts/open-prices/issues/1113)) ([d049a6e](https://github.com/openfoodfacts/open-prices/commit/d049a6e1637b890dbe2b8a0d3d159ba02e2b1078))

## [1.90.0](https://github.com/openfoodfacts/open-prices/compare/v1.89.0...v1.90.0) (2025-10-25)


### Features

* **Prices:** allow moderators to edit & delete any price ([#1086](https://github.com/openfoodfacts/open-prices/issues/1086)) ([fde4a9c](https://github.com/openfoodfacts/open-prices/commit/fde4a9cce9cb754d7685471137f627465c8c72c0))
* **Proofs:** allow moderators to edit & delete any proof ([#1087](https://github.com/openfoodfacts/open-prices/issues/1087)) ([97366a5](https://github.com/openfoodfacts/open-prices/commit/97366a565802d1544fe62b7d0c4f5a3380990e92))


### Bug Fixes

* increase timeout for `update_product_counts_task` ([#1100](https://github.com/openfoodfacts/open-prices/issues/1100)) ([33d2d4f](https://github.com/openfoodfacts/open-prices/commit/33d2d4f3d5ccca7b5b0e0fde30b4469d29160c70))
* **ML:** catch JSONDecodeError in Gemini's response ([#1091](https://github.com/openfoodfacts/open-prices/issues/1091)) ([4e59d05](https://github.com/openfoodfacts/open-prices/commit/4e59d056050905b2b9fffef19c6bd644dde90b79))
* **Proofs:** Prevent exception if there is any problem with the img thumbnail processing ([#1068](https://github.com/openfoodfacts/open-prices/issues/1068)) ([0fa9a1f](https://github.com/openfoodfacts/open-prices/commit/0fa9a1fa92369f407afedd4ee9c70028b07acbde))
* Wait 2s before fetching data using OFF API ([#1099](https://github.com/openfoodfacts/open-prices/issues/1099)) ([142fc56](https://github.com/openfoodfacts/open-prices/commit/142fc566df4be6658651917ecbc346050e4c7816))


### Technical

* **deps:** upgrade google-genai ([#1101](https://github.com/openfoodfacts/open-prices/issues/1101)) ([38d8098](https://github.com/openfoodfacts/open-prices/commit/38d8098fa284f798f9e2eb210fcf68b6ae4013e1))
* **Login:** return user_id & is_moderator info ([#1097](https://github.com/openfoodfacts/open-prices/issues/1097)) ([c8377ed](https://github.com/openfoodfacts/open-prices/commit/c8377ed9ed055e54142bb833741b289d6bf13073))
* update Triton URI ([#1093](https://github.com/openfoodfacts/open-prices/issues/1093)) ([5bb9a8e](https://github.com/openfoodfacts/open-prices/commit/5bb9a8e400a95fd3101777cbb375da9e8e4a25af))

## [1.89.0](https://github.com/openfoodfacts/open-prices/compare/v1.88.3...v1.89.0) (2025-10-18)


### Features

* **Prices:** API: new endpoint to fetch a price's history ([#1058](https://github.com/openfoodfacts/open-prices/issues/1058)) ([2f785b4](https://github.com/openfoodfacts/open-prices/commit/2f785b4fff82922c0f7d67deaaf613c27dcf1ed7))
* **Proofs:** API: new endpoint to fetch a proof's history ([#1083](https://github.com/openfoodfacts/open-prices/issues/1083)) ([6d62515](https://github.com/openfoodfacts/open-prices/commit/6d625159fd708b587560e529cde40e1833e8b82b))


### Technical

* **Challenges:** on create, init stats object ([#1079](https://github.com/openfoodfacts/open-prices/issues/1079)) ([0a4fa44](https://github.com/openfoodfacts/open-prices/commit/0a4fa44c5221970811f9d8fa8c00d912e62c9209))
* **History:** new method to get Price & Proof instance history list ([#1057](https://github.com/openfoodfacts/open-prices/issues/1057)) ([51dc616](https://github.com/openfoodfacts/open-prices/commit/51dc6163f039d2bf533433bdd0ba2894ec2b641f))
* **PriceTag:** post-prediction, normalize barcodes ([#1085](https://github.com/openfoodfacts/open-prices/issues/1085)) ([3fec3e5](https://github.com/openfoodfacts/open-prices/commit/3fec3e5f07465990789c3f6689b0fa926e494274))
* **Products:** Create in Product Opener: languages and country support ([#1081](https://github.com/openfoodfacts/open-prices/issues/1081)) ([860035c](https://github.com/openfoodfacts/open-prices/commit/860035c2fb82346b586c1ba97ff9d73974067974))
* **Users:** manage moderators ourselves. Don't sync with OFF ([#1077](https://github.com/openfoodfacts/open-prices/issues/1077)) ([11fcc66](https://github.com/openfoodfacts/open-prices/commit/11fcc666e2c0437ec31c30ba365660167e416a81))

## [1.88.3](https://github.com/openfoodfacts/open-prices/compare/v1.88.2...v1.88.3) (2025-10-16)


### Bug Fixes

* **Challenges:** fix filtering by status (annotated) ([#1078](https://github.com/openfoodfacts/open-prices/issues/1078)) ([3f655a9](https://github.com/openfoodfacts/open-prices/commit/3f655a971a513dbda1a21772d76e92ead87c2672))


### Technical

* **History:** add more tests on Proof.location & Price.product changes ([#1076](https://github.com/openfoodfacts/open-prices/issues/1076)) ([0d4ffea](https://github.com/openfoodfacts/open-prices/commit/0d4ffea3e8dd4b1440afac7b676ac6041db77440))
* **Shop Import:** move config data to a mapping file (JSON) for reuse ([#1070](https://github.com/openfoodfacts/open-prices/issues/1070)) ([278393e](https://github.com/openfoodfacts/open-prices/commit/278393e1a86aaaa120a189c3a66cd60378f45a07))

## [1.88.2](https://github.com/openfoodfacts/open-prices/compare/v1.88.1...v1.88.2) (2025-10-12)


### Technical

* **Challenges:** move validations to a seperate file ([#1064](https://github.com/openfoodfacts/open-prices/issues/1064)) ([796af93](https://github.com/openfoodfacts/open-prices/commit/796af93a4207506c0a67882696f493cc47793ab5))
* **Locations:** move validations to a dedicated file ([#1062](https://github.com/openfoodfacts/open-prices/issues/1062)) ([1c229f3](https://github.com/openfoodfacts/open-prices/commit/1c229f3233d2e6cfd2e94828364ca84f85835256))
* **OpenFoodFacts:** move cached taxonomy logic to common_openfoodfacts ([#1069](https://github.com/openfoodfacts/open-prices/issues/1069)) ([55ac249](https://github.com/openfoodfacts/open-prices/commit/55ac2498538f794d71fa55dbe267e11ac9764307))
* **Price Tags:** move validations to a seperate file ([#1065](https://github.com/openfoodfacts/open-prices/issues/1065)) ([44fdc9e](https://github.com/openfoodfacts/open-prices/commit/44fdc9ec63053a4af8a47e58c8dcd5b0043cf9c2))
* **Prices:** move validations to a seperate file ([#1067](https://github.com/openfoodfacts/open-prices/issues/1067)) ([9fdcd11](https://github.com/openfoodfacts/open-prices/commit/9fdcd11d6c097f64944494c7d9799e80baf6ccec))
* **Proofs:** move validations to a seperate file ([#1066](https://github.com/openfoodfacts/open-prices/issues/1066)) ([b7285ea](https://github.com/openfoodfacts/open-prices/commit/b7285eafc4ba72e55485771319329141b0395f93))

## [1.88.1](https://github.com/openfoodfacts/open-prices/compare/v1.88.0...v1.88.1) (2025-10-11)


### Bug Fixes

* **Proofs:** API: fix 500 error if date field missing ([#1059](https://github.com/openfoodfacts/open-prices/issues/1059)) ([72e362a](https://github.com/openfoodfacts/open-prices/commit/72e362a90ec6bd168c8df5cf0c0937f594387636))


### Technical

* **API:** Price & Proof create: add more tests ([#1061](https://github.com/openfoodfacts/open-prices/issues/1061)) ([e963aaa](https://github.com/openfoodfacts/open-prices/commit/e963aaa44b02202161d0ef00f5b37713df79878f))
* **History:** fix cleanup command. run more often (every night) ([#1055](https://github.com/openfoodfacts/open-prices/issues/1055)) ([c6df656](https://github.com/openfoodfacts/open-prices/commit/c6df656f66d6cf029b6c07f96ef1a7afeb664e40))
* **Products:** Product Opener API endpoints: restrict to PATCH method ([#1056](https://github.com/openfoodfacts/open-prices/issues/1056)) ([b9fc9d0](https://github.com/openfoodfacts/open-prices/commit/b9fc9d0a5e3caddbd4c3615f89955868ada55e60))

## [1.88.0](https://github.com/openfoodfacts/open-prices/compare/v1.87.0...v1.88.0) (2025-10-10)


### Features

* **Proofs:** track changes in a history table ([#1048](https://github.com/openfoodfacts/open-prices/issues/1048)) ([73f28f6](https://github.com/openfoodfacts/open-prices/commit/73f28f673e95bdb459ee67a3a98b8c34ab527102))


### Bug Fixes

* **similar-barcode:** remove barcodes with invalid checksum ([#1053](https://github.com/openfoodfacts/open-prices/issues/1053)) ([1cc9c2f](https://github.com/openfoodfacts/open-prices/commit/1cc9c2fc4982113b89e84deb707e838e77306189))


### Technical

* **History:** command to cleanup duplicate entries on a weekly basis ([#1051](https://github.com/openfoodfacts/open-prices/issues/1051)) ([6b36fbf](https://github.com/openfoodfacts/open-prices/commit/6b36fbf58f433dd84125796f0063f5337bb8b4e5))
* **Proofs:** History: add change_reason messages for context ([#1052](https://github.com/openfoodfacts/open-prices/issues/1052)) ([0db4476](https://github.com/openfoodfacts/open-prices/commit/0db4476ed5bc5be171a0db7f966bae5fb1d2152d))

## [1.87.0](https://github.com/openfoodfacts/open-prices/compare/v1.86.4...v1.87.0) (2025-10-09)


### Features

* **Prices:** track changes in a history table ([#976](https://github.com/openfoodfacts/open-prices/issues/976)) ([df31839](https://github.com/openfoodfacts/open-prices/commit/df31839a558e31c0fd92bf1c7a6fd25993ee6c8c))


### Bug Fixes

* **Challenges:** cron: call the challenge_tasks at 1:30 instead of 1:20. ref [#988](https://github.com/openfoodfacts/open-prices/issues/988) ([4498c93](https://github.com/openfoodfacts/open-prices/commit/4498c932fcb5bbeba692ff627b1b03473acfa622))


### Technical

* following normalize PR, add test on command and additional cleanup ([#1047](https://github.com/openfoodfacts/open-prices/issues/1047)) ([3cfb39f](https://github.com/openfoodfacts/open-prices/commit/3cfb39f0e6a281733b008b4fa7a03e7ad6917321))
* **Prices:** History: add change_reason messages for context ([#1016](https://github.com/openfoodfacts/open-prices/issues/1016)) ([9bb68fb](https://github.com/openfoodfacts/open-prices/commit/9bb68fb65c8c7d40984cbf861066173b51a85d63))

## [1.86.4](https://github.com/openfoodfacts/open-prices/compare/v1.86.3...v1.86.4) (2025-10-09)


### Bug Fixes

* normalize barcodes in prices and products tables ([#1045](https://github.com/openfoodfacts/open-prices/issues/1045)) ([04cb683](https://github.com/openfoodfacts/open-prices/commit/04cb6830affdbc14e3491d2257d17c048b44b8a4))

## [1.86.3](https://github.com/openfoodfacts/open-prices/compare/v1.86.2...v1.86.3) (2025-10-07)


### Technical

* **Products:** Automatically set the uploaded image as the selected front (english) ([#1041](https://github.com/openfoodfacts/open-prices/issues/1041)) ([981933a](https://github.com/openfoodfacts/open-prices/commit/981933a46b6ce80ddbed761681f649e949ba0d5d))

## [1.86.2](https://github.com/openfoodfacts/open-prices/compare/v1.86.1...v1.86.2) (2025-10-04)


### Bug Fixes

* **deps:** fix Redis import following upgrade of openfoodfacts-python ([#1038](https://github.com/openfoodfacts/open-prices/issues/1038)) ([f63cd31](https://github.com/openfoodfacts/open-prices/commit/f63cd31671eea6852f817df9e1d550d7e85a8af9))
* **deps:** fix Redis params following upgrade of openfoodfacts-python (2/2) ([#1040](https://github.com/openfoodfacts/open-prices/issues/1040)) ([8be9dc0](https://github.com/openfoodfacts/open-prices/commit/8be9dc04c8234484b327ab1c8af5b8e688e258cf))

## [1.86.1](https://github.com/openfoodfacts/open-prices/compare/v1.86.0...v1.86.1) (2025-10-04)


### Bug Fixes

* **settings:** rename OFF_ENVIRONEMENT to ENVIRONMENT ([#1036](https://github.com/openfoodfacts/open-prices/issues/1036)) ([d1b4d5d](https://github.com/openfoodfacts/open-prices/commit/d1b4d5d0601929e10cf7373a6c15ffd8dda39b1a))

## [1.86.0](https://github.com/openfoodfacts/open-prices/compare/v1.85.1...v1.86.0) (2025-10-04)


### Features

* **Products:** New API endpoints to update/add Product Opener products and images ([#1012](https://github.com/openfoodfacts/open-prices/issues/1012)) ([6851f91](https://github.com/openfoodfacts/open-prices/commit/6851f917e286fa5efe7314c4ff4b333da617daf3))


### Technical

* add missing OFF_DEFAULT_PASSWORD from secrets to .env (following [#1012](https://github.com/openfoodfacts/open-prices/issues/1012)) ([0c4eb96](https://github.com/openfoodfacts/open-prices/commit/0c4eb9638d05880e3958f89b1b512057253c4247))
* add more tests for non-available endpoints ([c2f4104](https://github.com/openfoodfacts/open-prices/commit/c2f410463887c6c4aa144b2eaa5194fd2c07bbcf))
* **Price Tags:** API: new filter by price_id ([#1033](https://github.com/openfoodfacts/open-prices/issues/1033)) ([7c460ba](https://github.com/openfoodfacts/open-prices/commit/7c460ba625161ba46e4c2530522adcedbf16ad79))
* **settings:** new OFF_ENVIRONMENT env variable ([89c6899](https://github.com/openfoodfacts/open-prices/commit/89c68994ea2492355e12102a9f3783f9224fa136))

## [1.85.1](https://github.com/openfoodfacts/open-prices/compare/v1.85.0...v1.85.1) (2025-10-02)


### Bug Fixes

* **Price Tags:** fix bug introduced by a small refactoring in the barcode similarity queryset ([#1032](https://github.com/openfoodfacts/open-prices/issues/1032)) ([5bab096](https://github.com/openfoodfacts/open-prices/commit/5bab0966fbb6719f901af65238a3649fb09c5c7a))


### Technical

* **Products:** API: new filter by source__isnull ([#1030](https://github.com/openfoodfacts/open-prices/issues/1030)) ([d758b78](https://github.com/openfoodfacts/open-prices/commit/d758b78535f6e8c0f3e0224e58e187b92d5d3e51))

## [1.85.0](https://github.com/openfoodfacts/open-prices/compare/v1.84.2...v1.85.0) (2025-10-02)


### Features

* implement a barcode similarity search feature for price tags ([#1009](https://github.com/openfoodfacts/open-prices/issues/1009)) ([da79d80](https://github.com/openfoodfacts/open-prices/commit/da79d80e627e0c9eae48826bad4006e64cf33bc8))
* **PriceTag:** fix some barcodes post-prediction with USD-specific rules ([#1022](https://github.com/openfoodfacts/open-prices/issues/1022)) ([8cd94e9](https://github.com/openfoodfacts/open-prices/commit/8cd94e931c6606a086f25799fc4c04d345c788b9))


### Bug Fixes

* **API:** Locations: order by ID by default instead of created ([#1017](https://github.com/openfoodfacts/open-prices/issues/1017)) ([71592ea](https://github.com/openfoodfacts/open-prices/commit/71592eab519888d6f36163d389137143a4d94e9b))
* **API:** Prices: order by ID by default instead of created ([#1015](https://github.com/openfoodfacts/open-prices/issues/1015)) ([df97f53](https://github.com/openfoodfacts/open-prices/commit/df97f53d6c76ca17bc4d18f77a86c8fe751ae254))
* **API:** Proofs: order by ID by default instead of created ([#1014](https://github.com/openfoodfacts/open-prices/issues/1014)) ([a27a40a](https://github.com/openfoodfacts/open-prices/commit/a27a40a3ed34a8bea4f950718b8d7c30c958d3cd))
* **Migration:** fix price migration 0012 (ArrayField) ([#1005](https://github.com/openfoodfacts/open-prices/issues/1005)) ([f6112e6](https://github.com/openfoodfacts/open-prices/commit/f6112e667a33a26aa034c0173d7842f0494cb294))
* return "status": "duplicate" when a duplicate proof is uploaded ([#983](https://github.com/openfoodfacts/open-prices/issues/983)) ([79a8e99](https://github.com/openfoodfacts/open-prices/commit/79a8e99ad884de7a0b241949eca3b40e96b819f9))


### Technical

* **Challenges:** improve set_tags methods. new reset_tags methods ([#1007](https://github.com/openfoodfacts/open-prices/issues/1007)) ([cb61549](https://github.com/openfoodfacts/open-prices/commit/cb61549520988e47684de4d6eb4c30d340a5e038))
* **Locations:** return "detail": "duplicate" when a duplicate location is created ([#1019](https://github.com/openfoodfacts/open-prices/issues/1019)) ([52ea4f4](https://github.com/openfoodfacts/open-prices/commit/52ea4f40f015510b679aa41ab5c5555e145b4eb4))
* **Price Tags:** small refactoring in the barcode similarity queryset. ref [#1009](https://github.com/openfoodfacts/open-prices/issues/1009) ([83fed73](https://github.com/openfoodfacts/open-prices/commit/83fed735678783db58070e0ac9ba3cfc1df8f78e))
* **README:** Add more info on Open Prices API & reuse ([#1013](https://github.com/openfoodfacts/open-prices/issues/1013)) ([47aba2b](https://github.com/openfoodfacts/open-prices/commit/47aba2bc74953a8c2410606cde5a4ea09f25b3b8))
* **README:** new weekly meeting day (Thursday instead of Wednesday). closes [#1026](https://github.com/openfoodfacts/open-prices/issues/1026) ([5dd4349](https://github.com/openfoodfacts/open-prices/commit/5dd43498f0fb19e29909b9fd2c3e0229e45f9d05))
* **Stats:** avoid count fields being None (default 0) ([#1027](https://github.com/openfoodfacts/open-prices/issues/1027)) ([c3d6791](https://github.com/openfoodfacts/open-prices/commit/c3d6791843ceb04f94fbf8d0c9c4747a8b316781))

## [1.84.2](https://github.com/openfoodfacts/open-prices/compare/v1.84.1...v1.84.2) (2025-09-20)


### Bug Fixes

* **Challenges:** in product ranking stats store brands instead of brands_tags. ref [#1003](https://github.com/openfoodfacts/open-prices/issues/1003) ([dad91d4](https://github.com/openfoodfacts/open-prices/commit/dad91d41e6a36f2c705a1eeeb31206624d56c5f5))


### Technical

* **Users:** Stats: new year_count & challenge_count ([#1006](https://github.com/openfoodfacts/open-prices/issues/1006)) ([a55b4ef](https://github.com/openfoodfacts/open-prices/commit/a55b4efee84feb18f4bfd2faf94bbbc677b80f71))

## [1.84.1](https://github.com/openfoodfacts/open-prices/compare/v1.84.0...v1.84.1) (2025-09-20)


### Technical

* **Challenges:** enrich location ranking stats with extra fields (for display in the frontend) ([#1001](https://github.com/openfoodfacts/open-prices/issues/1001)) ([3e0bc35](https://github.com/openfoodfacts/open-prices/commit/3e0bc358594ca9ea16b2fc45e760425b51b4fe48))
* **Challenges:** new product price count ranking ([#1003](https://github.com/openfoodfacts/open-prices/issues/1003)) ([d3122d9](https://github.com/openfoodfacts/open-prices/commit/d3122d9477efe6eddc41e20c4a3073bc0d779878))

## [1.84.0](https://github.com/openfoodfacts/open-prices/compare/v1.83.3...v1.84.0) (2025-09-19)


### Features

* **Challenges:** allow to restrict on a list of locations (for local challenges) ([#992](https://github.com/openfoodfacts/open-prices/issues/992)) ([0f30bf3](https://github.com/openfoodfacts/open-prices/commit/0f30bf35c275137d8450c5fa5c25631164dd9d57))
* **Proofs:** allow to filter by `image_md5_hash` ([#984](https://github.com/openfoodfacts/open-prices/issues/984)) ([b11d5ff](https://github.com/openfoodfacts/open-prices/commit/b11d5ff0c5aac1f681634513624b1eabc8391298))


### Technical

* Add labeler rule for challenges directory ([25a39c5](https://github.com/openfoodfacts/open-prices/commit/25a39c53de8436a9c946a26aa8d225d426391727))
* Add labeler rules for Challenges files ([49cee56](https://github.com/openfoodfacts/open-prices/commit/49cee56b568c4b5cb3168b9d768e4660d836a3bd))
* **Challenges:** new location price count rankings (location id, city & country) ([#995](https://github.com/openfoodfacts/open-prices/issues/995)) ([7d1f0ee](https://github.com/openfoodfacts/open-prices/commit/7d1f0ee8c65d7ff18ebf49dbb63854a847f2ebfc))
* **Challenges:** new user_count stat ([#997](https://github.com/openfoodfacts/open-prices/issues/997)) ([e909aa3](https://github.com/openfoodfacts/open-prices/commit/e909aa31509c6035a690859faa3a3f1d53f74c33))
* **Challenges:** rename the user ranking stats to clarify ([#993](https://github.com/openfoodfacts/open-prices/issues/993)) ([d0ea8f7](https://github.com/openfoodfacts/open-prices/commit/d0ea8f799cdd6d9be6aecbcbf9b7339bd4844aba))
* **Prices:** transform labels_tags & origins_tags from JSONField to ArrayField ([#998](https://github.com/openfoodfacts/open-prices/issues/998)) ([7318cf4](https://github.com/openfoodfacts/open-prices/commit/7318cf461f86f9544d623ed86ca6b39e00cc1347))
* update the remove_duplicate_proofs.py script ([#981](https://github.com/openfoodfacts/open-prices/issues/981)) ([e57adb7](https://github.com/openfoodfacts/open-prices/commit/e57adb70d665fa4de36dfbc875d2387332e4b831))
* use Triton server running on GPU for ML inference ([#1000](https://github.com/openfoodfacts/open-prices/issues/1000)) ([791ac19](https://github.com/openfoodfacts/open-prices/commit/791ac19f0041a466ac422a8e3cf62aec4e918ed9))

## [1.83.3](https://github.com/openfoodfacts/open-prices/compare/v1.83.2...v1.83.3) (2025-09-14)


### Technical

* **Challenges:** new price_count & price_from_user_proof_count ranking stats ([#991](https://github.com/openfoodfacts/open-prices/issues/991)) ([205708e](https://github.com/openfoodfacts/open-prices/commit/205708e0fdbf677e4aad39087e0736f47ed1a45f))
* **Challenges:** new proof_count ranking stat ([#989](https://github.com/openfoodfacts/open-prices/issues/989)) ([1c1a28c](https://github.com/openfoodfacts/open-prices/commit/1c1a28c7c2f936351f9d3d6cb26e060fe7716e42))

## [1.83.2](https://github.com/openfoodfacts/open-prices/compare/v1.83.1...v1.83.2) (2025-09-14)


### Bug Fixes

* **Challenges:** forgot to call the update stats task every night ([#988](https://github.com/openfoodfacts/open-prices/issues/988)) ([e4c404a](https://github.com/openfoodfacts/open-prices/commit/e4c404a6aeef0c9b730c33573d1e973210c40c9b))
* **Prices:** allow to create prices with 3 decimals ([#973](https://github.com/openfoodfacts/open-prices/issues/973)) ([0e946d3](https://github.com/openfoodfacts/open-prices/commit/0e946d3e0833803eade151bcbddc4d91073bd0eb))


### Technical

* **Proofs:** add a CLI command to compute the MD5 hash of image files ([#980](https://github.com/openfoodfacts/open-prices/issues/980)) ([38a48c5](https://github.com/openfoodfacts/open-prices/commit/38a48c5ce9bac2281ff0cc209257e0ae39ec1268))
* **Stats:** User & TotalStats: new proof_currency_count ([#986](https://github.com/openfoodfacts/open-prices/issues/986)) ([53ed493](https://github.com/openfoodfacts/open-prices/commit/53ed4936a25b9959e92aebfbcb26f93094752c3b))

## [1.83.1](https://github.com/openfoodfacts/open-prices/compare/v1.83.0...v1.83.1) (2025-09-09)


### Bug Fixes

* return HTTP 201 when uploading duplicate proof on Smooth app ([#978](https://github.com/openfoodfacts/open-prices/issues/978)) ([84e1c19](https://github.com/openfoodfacts/open-prices/commit/84e1c19a3c8f6993e2733c7a366f4c0c48a75325))


### Technical

* ignore .envrc in .gitignore ([#982](https://github.com/openfoodfacts/open-prices/issues/982)) ([354db7d](https://github.com/openfoodfacts/open-prices/commit/354db7d9b7eabb56e6593cd8da4fd8f9644f1c88))

## [1.83.0](https://github.com/openfoodfacts/open-prices/compare/v1.82.1...v1.83.0) (2025-09-05)


### Features

* **Ml,ReceiptItems:** lookup product code using product names ([#952](https://github.com/openfoodfacts/open-prices/issues/952)) ([58902c6](https://github.com/openfoodfacts/open-prices/commit/58902c67087c400c1852ce1a112ab513b876d448))
* prevent duplicate proof upload ([#964](https://github.com/openfoodfacts/open-prices/issues/964)) ([8e6319e](https://github.com/openfoodfacts/open-prices/commit/8e6319efb13157368e4f178cb6c52826607b4125))


### Bug Fixes

* **API:** Make the Bearer token prefix case-insensitive ([#971](https://github.com/openfoodfacts/open-prices/issues/971)) ([fe57e5d](https://github.com/openfoodfacts/open-prices/commit/fe57e5d427998f386c4563013b424f997555311c))
* **API:** Proof upload: if the token is wrong, return a 400 instead of a 201 (and creating it anonymously) ([#969](https://github.com/openfoodfacts/open-prices/issues/969)) ([1385f7b](https://github.com/openfoodfacts/open-prices/commit/1385f7bd40a458d604938b00c813b9c00dd54831))
* **Proofs:** allow a date of tomorrow to manage users in future time zones ([#972](https://github.com/openfoodfacts/open-prices/issues/972)) ([152f456](https://github.com/openfoodfacts/open-prices/commit/152f456871027623471ccca0db0fb68013fcf6a1))
* using 'type: ' makes mypy crashes ([#968](https://github.com/openfoodfacts/open-prices/issues/968)) ([9e0329c](https://github.com/openfoodfacts/open-prices/commit/9e0329c576ffeb1cde19027ebdcd2b5d65d556a0))


### Technical

* add `anonymize_receipts.py` script ([#970](https://github.com/openfoodfacts/open-prices/issues/970)) ([d73db67](https://github.com/openfoodfacts/open-prices/commit/d73db67b770a340e8100788aae23e89aac77ba3b))
* **Challenges:** add extra stats: proof_location_count & price_product_count ([#960](https://github.com/openfoodfacts/open-prices/issues/960)) ([f032172](https://github.com/openfoodfacts/open-prices/commit/f0321724296407d0c4722175e64be21943ec909b))
* **Django:** cleanup remaining comments regarding DB mgmt ([#966](https://github.com/openfoodfacts/open-prices/issues/966)) ([0c6e109](https://github.com/openfoodfacts/open-prices/commit/0c6e1096288eb5fff50c42459ce36adefc401beb))
* **Locations:** improve the duplicate mechanism (catch the ValidationError) ([#965](https://github.com/openfoodfacts/open-prices/issues/965)) ([87da4c1](https://github.com/openfoodfacts/open-prices/commit/87da4c19d457828e9729987de50682954871b74b))
* remove ref to latest release please hash ([#955](https://github.com/openfoodfacts/open-prices/issues/955)) ([54785f3](https://github.com/openfoodfacts/open-prices/commit/54785f3f98ee59489a32930dc6049bc5b2ae4431))
* remove required arguments for makemigrations ([#967](https://github.com/openfoodfacts/open-prices/issues/967)) ([5ef62b8](https://github.com/openfoodfacts/open-prices/commit/5ef62b8e2a0b48085f2863ead4f1e20909f82d32))
* use Q2_SYNC=True when running tests ([4748af5](https://github.com/openfoodfacts/open-prices/commit/4748af5a290e948692217b92cb461fde4577f337))

## [1.82.1](https://github.com/openfoodfacts/open-prices/compare/v1.82.0...v1.82.1) (2025-08-25)


### Bug Fixes

* **API:** Products: order by ID by default instead of `created` ([#947](https://github.com/openfoodfacts/open-prices/issues/947)) ([25db18f](https://github.com/openfoodfacts/open-prices/commit/25db18f9dc9582e159428a23f96ccac2066e0eb8))
* **API:** use ANY instead if ILIKE queries for Postgres ARRAY fields filters ([#945](https://github.com/openfoodfacts/open-prices/issues/945)) ([0b91004](https://github.com/openfoodfacts/open-prices/commit/0b9100465e4e7a10c8aceda6fecc4d9660a5c21e))


### Technical

* update to release please v4.3 ([#953](https://github.com/openfoodfacts/open-prices/issues/953)) ([13d9c09](https://github.com/openfoodfacts/open-prices/commit/13d9c095c346e62cb6bab29d35172db6dada859e))

## [1.82.0](https://github.com/openfoodfacts/open-prices/compare/v1.81.8...v1.82.0) (2025-08-17)


### Features

* **Challenges:** new stats field. calculated every night. stored in a JSONField. ([#941](https://github.com/openfoodfacts/open-prices/issues/941)) ([9161c86](https://github.com/openfoodfacts/open-prices/commit/9161c8650d08d31c47dbdb687cc0db631df0f365))


### Bug Fixes

* add new environment variables ([#923](https://github.com/openfoodfacts/open-prices/issues/923)) ([4ec3f27](https://github.com/openfoodfacts/open-prices/commit/4ec3f27336fbcd0b0c61506def9d1dd5c452bb6a))


### Technical

* **Proofs:** move duplicate queryset to model + test ([#937](https://github.com/openfoodfacts/open-prices/issues/937)) ([542832a](https://github.com/openfoodfacts/open-prices/commit/542832a7ca028ae80b0c2b543e47630fe0e8dd2f))

## [1.81.8](https://github.com/openfoodfacts/open-prices/compare/v1.81.7...v1.81.8) (2025-08-13)


### Bug Fixes

* associate prices to ref proof (remove_duplicate_proofs) ([#935](https://github.com/openfoodfacts/open-prices/issues/935)) ([87cc1ac](https://github.com/openfoodfacts/open-prices/commit/87cc1aca18b51c573cf1799f4dd711efcb7e12f3))
* check raw image MD5 in script to delete duplicate proofs ([#920](https://github.com/openfoodfacts/open-prices/issues/920)) ([055eea2](https://github.com/openfoodfacts/open-prices/commit/055eea250bb8fa7d9636f50532cfa06e6a83d3f8))
* update `remove_duplicates` script ([#928](https://github.com/openfoodfacts/open-prices/issues/928)) ([6736354](https://github.com/openfoodfacts/open-prices/commit/6736354ef22d4f7666c8c424db73df859d9a66e2))


### Technical

* add new documentation pages ([#925](https://github.com/openfoodfacts/open-prices/issues/925)) ([a518104](https://github.com/openfoodfacts/open-prices/commit/a518104b5549ee8e8ff9b0a14fdb1b40ace3f4b1))
* add new pages to menu ([#927](https://github.com/openfoodfacts/open-prices/issues/927)) ([ab1df90](https://github.com/openfoodfacts/open-prices/commit/ab1df90bb76fc36fbbe5ebe06e70f747dbe62c13))
* fix missing line return in local-development.md ([#932](https://github.com/openfoodfacts/open-prices/issues/932)) ([5cb3cab](https://github.com/openfoodfacts/open-prices/commit/5cb3caba814e97bdf12098de2a092f20ee231335))
* Update README.md ([#929](https://github.com/openfoodfacts/open-prices/issues/929)) ([fe31c3b](https://github.com/openfoodfacts/open-prices/commit/fe31c3b2bb885c06de275d256392a2cdda470dfe))

## [1.81.7](https://github.com/openfoodfacts/open-prices/compare/v1.81.6...v1.81.7) (2025-08-12)


### Bug Fixes

* add an envvar to control async requests to Gemini for price tags ([#921](https://github.com/openfoodfacts/open-prices/issues/921)) ([605f043](https://github.com/openfoodfacts/open-prices/commit/605f043aa0aecfc35025a3d3fa6eba36dc6723d4))

## [1.81.6](https://github.com/openfoodfacts/open-prices/compare/v1.81.5...v1.81.6) (2025-08-11)


### Bug Fixes

* fix INVALID_ARGUMENT when calling Gemini ([#918](https://github.com/openfoodfacts/open-prices/issues/918)) ([de36a0a](https://github.com/openfoodfacts/open-prices/commit/de36a0a9a73ed4c55826b4383505b799451e2bb0))
* override `ready_for_validation_price_tag` to False for Smoothie ([#908](https://github.com/openfoodfacts/open-prices/issues/908)) ([f9e234f](https://github.com/openfoodfacts/open-prices/commit/f9e234f8a9814de5e5027388a941581a764b8de7))


### Technical

* **Proofs:** move cropping logic to utils ([#914](https://github.com/openfoodfacts/open-prices/issues/914)) ([b89c98a](https://github.com/openfoodfacts/open-prices/commit/b89c98a94d2d96a8f4f6d6d64f2d0ed36d8a032d))
* use `europe-west1` location ([#919](https://github.com/openfoodfacts/open-prices/issues/919)) ([b366ba4](https://github.com/openfoodfacts/open-prices/commit/b366ba419c0ae70aaa2e3a87bd9f3f817e315650))

## [1.81.5](https://github.com/openfoodfacts/open-prices/compare/v1.81.4...v1.81.5) (2025-08-10)


### Bug Fixes

* fix proof extraction script and extract_from_receipt function ([#911](https://github.com/openfoodfacts/open-prices/issues/911)) ([fb69a0f](https://github.com/openfoodfacts/open-prices/commit/fb69a0f5bc207bbd5d6438950a2ee07d8d9c7752))
* improve cleanup scripts ([#906](https://github.com/openfoodfacts/open-prices/issues/906)) ([0f08eec](https://github.com/openfoodfacts/open-prices/commit/0f08eecf7f3bbdc2e4ff6b97485861e649116f58))


### Technical

* **Proofs:** add admin integration for prediction models ([#913](https://github.com/openfoodfacts/open-prices/issues/913)) ([3e19a4d](https://github.com/openfoodfacts/open-prices/commit/3e19a4d6378339e5e171633ec41f50976e45c56f))

## [1.81.4](https://github.com/openfoodfacts/open-prices/compare/v1.81.3...v1.81.4) (2025-08-08)


### Bug Fixes

* fix `get_predicted_price` method ([#904](https://github.com/openfoodfacts/open-prices/issues/904)) ([973ea75](https://github.com/openfoodfacts/open-prices/commit/973ea75f6017a9f9cf08f012b292ac43213ff400))
* fix AttributeError in get_predicted_price ([#907](https://github.com/openfoodfacts/open-prices/issues/907)) ([70fdc73](https://github.com/openfoodfacts/open-prices/commit/70fdc73787e370b8819e6ac6d7aaeb7325b974fc))
* fix JSONDecodeError when parsing receipt prediction ([#910](https://github.com/openfoodfacts/open-prices/issues/910)) ([f76882e](https://github.com/openfoodfacts/open-prices/commit/f76882e2f21101bc947fc4a88671ec4ed03e4f42))


### Technical

* add script to remove duplicate proofs ([#902](https://github.com/openfoodfacts/open-prices/issues/902)) ([b4d6e6b](https://github.com/openfoodfacts/open-prices/commit/b4d6e6b14db7a7557cb4d367f57ac00e84574122))

## [1.81.3](https://github.com/openfoodfacts/open-prices/compare/v1.81.2...v1.81.3) (2025-08-07)


### Bug Fixes

* don't process proofs that were just uploaded ([#901](https://github.com/openfoodfacts/open-prices/issues/901)) ([95f587a](https://github.com/openfoodfacts/open-prices/commit/95f587ac04a5af8418914893c9d3c0f596a9615d))


### Technical

* add a script to detect duplicated prices ([#900](https://github.com/openfoodfacts/open-prices/issues/900)) ([5e37adc](https://github.com/openfoodfacts/open-prices/commit/5e37adc7355eceb2e4a2b1727d9c6ad7c58715e0))
* **Price Tag:** predictions: move the tags helper methods to ml. Adapt to schema v2 ([#897](https://github.com/openfoodfacts/open-prices/issues/897)) ([937d1e4](https://github.com/openfoodfacts/open-prices/commit/937d1e4fff6a977489041d0b22de80fff45379aa))
* **Price Tags:** predictions: update the matching script logic following changes in the schema ([#898](https://github.com/openfoodfacts/open-prices/issues/898)) ([fd92aa4](https://github.com/openfoodfacts/open-prices/commit/fd92aa421ea2915ed68bcb347e2da375c35c05da))

## [1.81.2](https://github.com/openfoodfacts/open-prices/compare/v1.81.1...v1.81.2) (2025-08-04)


### Bug Fixes

* only create once the Google genai client ([#891](https://github.com/openfoodfacts/open-prices/issues/891)) ([5dc9230](https://github.com/openfoodfacts/open-prices/commit/5dc9230dbb81184f1df2fd8a66231c646ef4031c))

## [1.81.1](https://github.com/openfoodfacts/open-prices/compare/v1.81.0...v1.81.1) (2025-08-04)


### Bug Fixes

* upgrade certifi version ([#889](https://github.com/openfoodfacts/open-prices/issues/889)) ([9159bfd](https://github.com/openfoodfacts/open-prices/commit/9159bfd3e141dd09b3dbaeadd48bd3ccfd684b02))

## [1.81.0](https://github.com/openfoodfacts/open-prices/compare/v1.80.2...v1.81.0) (2025-07-24)


### Features

* **Price tags:** improve price tag extraction using Gemini (new schema, async, store thought tokens) ([#885](https://github.com/openfoodfacts/open-prices/issues/885)) ([6a8ebfb](https://github.com/openfoodfacts/open-prices/commit/6a8ebfb90fc9eb8b9cb96ac1748ae3c689ab2c2c))

## [1.80.2](https://github.com/openfoodfacts/open-prices/compare/v1.80.1...v1.80.2) (2025-07-23)


### Bug Fixes

* **Stats:** fix update of challenge_count. ref [#852](https://github.com/openfoodfacts/open-prices/issues/852) ([856d318](https://github.com/openfoodfacts/open-prices/commit/856d318317e1816661cfbdee43ed84f2c04ac4d1))
* use google-genai instead of google-generativeai package ([#883](https://github.com/openfoodfacts/open-prices/issues/883)) ([5f248ad](https://github.com/openfoodfacts/open-prices/commit/5f248ad3e820817efa7d53bc00d32e7187cde096))


### Technical

* add GOOGLE_CREDENTIALS from secrets to .env ([#884](https://github.com/openfoodfacts/open-prices/issues/884)) ([390415b](https://github.com/openfoodfacts/open-prices/commit/390415b3e5f4c619e47522aa8cc62d572f3e55b2))
* **Price tags:** Add new statuses 'no_barcode' (5) & 'other' (10) ([#879](https://github.com/openfoodfacts/open-prices/issues/879)) ([55e1ab0](https://github.com/openfoodfacts/open-prices/commit/55e1ab064d4e134169637646e23c13f07a82e20b))
* **Prices:** new source url following changes in the frontend (price tag assistant) ([50f1608](https://github.com/openfoodfacts/open-prices/commit/50f1608f687e32dad81f594a6979e931b96107f0))

## [1.80.1](https://github.com/openfoodfacts/open-prices/compare/v1.80.0...v1.80.1) (2025-07-08)


### Bug Fixes

* fix livecheck command ([#874](https://github.com/openfoodfacts/open-prices/issues/874)) ([c1176f2](https://github.com/openfoodfacts/open-prices/commit/c1176f2c9811211d64b0424b3eb2d8b8e15f774c))
* normalize `price.label_tags` taxonomized values ([#868](https://github.com/openfoodfacts/open-prices/issues/868)) ([bf6cf93](https://github.com/openfoodfacts/open-prices/commit/bf6cf93214046779b249e19442e28aac2bea46fc))
* we should return but not raise Response ([#872](https://github.com/openfoodfacts/open-prices/issues/872)) ([eb6acbd](https://github.com/openfoodfacts/open-prices/commit/eb6acbd12df04cd56cdea123a0e20f8e2c7c769c))


### Technical

* create merge-conflicts-autolabel.yml ([470bc8b](https://github.com/openfoodfacts/open-prices/commit/470bc8b51570eb31d031c94ef4ae7a4d53621857))
* Update github-projects.yml for PRs ([ab1dbb2](https://github.com/openfoodfacts/open-prices/commit/ab1dbb2c510310e3fffe0917d9de3ddff9729d28))

## [1.80.0](https://github.com/openfoodfacts/open-prices/compare/v1.79.4...v1.80.0) (2025-07-04)


### Features

* **API:** Prices: Add filter on location__osm_name__contains & product_name ([#862](https://github.com/openfoodfacts/open-prices/issues/862)) ([b484345](https://github.com/openfoodfacts/open-prices/commit/b48434513145f1b194f838ee6c03f97f6d87fff9))


### Bug Fixes

* fix bug in Redis update listener ([#870](https://github.com/openfoodfacts/open-prices/issues/870)) ([70b0c8e](https://github.com/openfoodfacts/open-prices/commit/70b0c8e7d12f29eb28e67d3e5fcf1a3d867bd388))
* **ML:** catch error returned when proof not found during receipt prediction (Sentry) ([5f4f74a](https://github.com/openfoodfacts/open-prices/commit/5f4f74a0b149064e3b90ffea9e748e949418bfc3))

## [1.79.4](https://github.com/openfoodfacts/open-prices/compare/v1.79.3...v1.79.4) (2025-06-11)


### Bug Fixes

* **ML:** catch error returned when proof not found during prediction (Sentry) ([438e2d3](https://github.com/openfoodfacts/open-prices/commit/438e2d37e97c1b1748b2cadd4a268655befb3778))

## [1.79.3](https://github.com/openfoodfacts/open-prices/compare/v1.79.2...v1.79.3) (2025-05-20)


### Technical

* generate schema (update) ([#849](https://github.com/openfoodfacts/open-prices/issues/849)) ([ed4affb](https://github.com/openfoodfacts/open-prices/commit/ed4affb3657ed20c5afcc268c89985dbe8d17164))
* **Stats:** new Challenge count ([#852](https://github.com/openfoodfacts/open-prices/issues/852)) ([fdfa103](https://github.com/openfoodfacts/open-prices/commit/fdfa1033e939446c9de53fa4703315f5629e3d5c))
* **Stats:** new Challenge price & proof counts ([#853](https://github.com/openfoodfacts/open-prices/issues/853)) ([0d97e89](https://github.com/openfoodfacts/open-prices/commit/0d97e89a9fe502e09d499ad816b6abf24532fe3c))

## [1.79.2](https://github.com/openfoodfacts/open-prices/compare/v1.79.1...v1.79.2) (2025-05-12)


### Bug Fixes

* **ML:** catch error returned when price_tag not found during prediction (Sentry) ([2992877](https://github.com/openfoodfacts/open-prices/commit/299287796ae0356b677a4c4582257029bdb022d0))
* **Proofs:** Tests: better tear down tests creating image files ([706bd89](https://github.com/openfoodfacts/open-prices/commit/706bd89f8fe0fbc500090a89db85dc475498b154))

## [1.79.1](https://github.com/openfoodfacts/open-prices/compare/v1.79.0...v1.79.1) (2025-05-11)


### Technical

* **OpenFoodFacts:** create a dedicated barcode_is_valid method ([#844](https://github.com/openfoodfacts/open-prices/issues/844)) ([6b9aa55](https://github.com/openfoodfacts/open-prices/commit/6b9aa55451e97568f99c8cba1e959eefbb16743d))

## [1.79.0](https://github.com/openfoodfacts/open-prices/compare/v1.78.0...v1.79.0) (2025-05-11)


### Features

* **Price Tag:** predictions: helper methods to know if the detected data is "valid" ([#838](https://github.com/openfoodfacts/open-prices/issues/838)) ([4c6d8a7](https://github.com/openfoodfacts/open-prices/commit/4c6d8a7e8c22b4aa98665a6fc35c52af7a629c13))
* **Price Tag:** predictions: set price_tag tags on prediction creation ([#843](https://github.com/openfoodfacts/open-prices/issues/843)) ([345d876](https://github.com/openfoodfacts/open-prices/commit/345d876a2df18cc2dcc940b08406a5fed1b8a5fe))


### Bug Fixes

* **Products:** remove off_pro from source choice list ([#842](https://github.com/openfoodfacts/open-prices/issues/842)) ([0ae11c9](https://github.com/openfoodfacts/open-prices/commit/0ae11c985a28037beaddf51e416a849a1b011de5))


### Technical

* **Price Tag:** move post_save signal logic in a dedicated method. ref [#843](https://github.com/openfoodfacts/open-prices/issues/843) ([5693d4e](https://github.com/openfoodfacts/open-prices/commit/5693d4eb78faac956a165d89824a6a85b7375edc))
* **Prices:** move update_tags logic to a model helper method. ref [#811](https://github.com/openfoodfacts/open-prices/issues/811) ([0688163](https://github.com/openfoodfacts/open-prices/commit/068816363176af2f8fe0df483c0e77e091999fbb))

## [1.78.0](https://github.com/openfoodfacts/open-prices/compare/v1.77.0...v1.78.0) (2025-05-09)


### Features

* **Challenges:** new task to set Price & Proof tag every night ([#837](https://github.com/openfoodfacts/open-prices/issues/837)) ([20beab1](https://github.com/openfoodfacts/open-prices/commit/20beab1b2a10486b553b25f217e96abb93996074))
* **Price Tags:** API: new filter by tags (contains) ([#835](https://github.com/openfoodfacts/open-prices/issues/835)) ([5a9e049](https://github.com/openfoodfacts/open-prices/commit/5a9e049075f9695d605c35c44367159699eba7b4))
* **Price Tags:** new tags field (arrayfield) ([#834](https://github.com/openfoodfacts/open-prices/issues/834)) ([5ccd096](https://github.com/openfoodfacts/open-prices/commit/5ccd0968dfb5b958b755cd5e9b55752352e6a316))


### Bug Fixes

* **Prices:** also look at category_tag for in_challenge checks ([#832](https://github.com/openfoodfacts/open-prices/issues/832)) ([5501cbe](https://github.com/openfoodfacts/open-prices/commit/5501cbeb1a52714dafaa393a6b5b0e2da7f0bb1e))


### Technical

* **Prices:** add extra prints in product_name script. ref [#829](https://github.com/openfoodfacts/open-prices/issues/829) ([82708f4](https://github.com/openfoodfacts/open-prices/commit/82708f4a5188e5f5781e23d2a2128ebf4ac8886e))
* **Proofs:** improve PriceTag & ReceiptItem matching script performance ([#836](https://github.com/openfoodfacts/open-prices/issues/836)) ([4f57374](https://github.com/openfoodfacts/open-prices/commit/4f57374f077b78feafe4d55f7e5947897621afc9))
* **Proofs:** use existing product for tests ([682e854](https://github.com/openfoodfacts/open-prices/commit/682e8542d73ac1b5180ae338e467843894edb207))

## [1.77.0](https://github.com/openfoodfacts/open-prices/compare/v1.76.1...v1.77.0) (2025-05-06)


### Features

* **Prices:** script to set missing product_name from PriceTag & ReceiptItem ([#829](https://github.com/openfoodfacts/open-prices/issues/829)) ([7c58b63](https://github.com/openfoodfacts/open-prices/commit/7c58b63ba04acc56c940e5d396ee0096334cc148))


### Bug Fixes

* **Prices:** fix script border case where PriceTag or ReceiptItem is not exactly linked to a price. ref [#829](https://github.com/openfoodfacts/open-prices/issues/829) ([8fdbba2](https://github.com/openfoodfacts/open-prices/commit/8fdbba22c68c06a5cb079c8da22872244a71fe93))


### Technical

* Add edit button to doc ([#825](https://github.com/openfoodfacts/open-prices/issues/825)) ([08a7066](https://github.com/openfoodfacts/open-prices/commit/08a7066c61a3db02adf01128228a6a5889d27ca1))
* design promo ([#805](https://github.com/openfoodfacts/open-prices/issues/805)) ([a56fb94](https://github.com/openfoodfacts/open-prices/commit/a56fb9438235c03acf8f2536e06c0bb613c42716))
* **Prices:** new has_product_name queryset. ref [#827](https://github.com/openfoodfacts/open-prices/issues/827) ([f50fed7](https://github.com/openfoodfacts/open-prices/commit/f50fed73e8500b9eb65df6d887bb23706429a7eb))
* **Proofs:** new helper methods to easily access PriceTag & ReceiptItem predicted data. ref [#827](https://github.com/openfoodfacts/open-prices/issues/827) ([e846c89](https://github.com/openfoodfacts/open-prices/commit/e846c892c371e10b07fef21ba723dc331783969d))
* **Proofs:** new PriceTag & ReceiptItem has_price_product_name_empty queryset. ref [#827](https://github.com/openfoodfacts/open-prices/issues/827) ([f3ef153](https://github.com/openfoodfacts/open-prices/commit/f3ef1538f45f38da406ffe61cedc9fcf5f2ab660))

## [1.76.1](https://github.com/openfoodfacts/open-prices/compare/v1.76.0...v1.76.1) (2025-04-29)


### Technical

* **Challenges:** set the price's proof tag on price create (if the price belongs to an ongoing challenge) ([#823](https://github.com/openfoodfacts/open-prices/issues/823)) ([8a4a9fc](https://github.com/openfoodfacts/open-prices/commit/8a4a9fc05eb0ac527bf9f47308ff243ade47e7e6))

## [1.76.0](https://github.com/openfoodfacts/open-prices/compare/v1.75.0...v1.76.0) (2025-04-28)


### Features

* **Proofs:** API: new filter by tags (contains) ([#821](https://github.com/openfoodfacts/open-prices/issues/821)) ([94ab329](https://github.com/openfoodfacts/open-prices/commit/94ab329848c81ad649965cfbdb3d2451bb834ac0))
* **Proofs:** new tags field (arrayfield) ([#817](https://github.com/openfoodfacts/open-prices/issues/817)) ([2a0b5ba](https://github.com/openfoodfacts/open-prices/commit/2a0b5ba03be23ef052ab0c6b831a08056ed9506e))


### Technical

* **Challenges:** new Proof queryset & property to filter on the ones part of a challenge ([#819](https://github.com/openfoodfacts/open-prices/issues/819)) ([14548ec](https://github.com/openfoodfacts/open-prices/commit/14548ecb6278b457ebe9d2a9bb6cb32749a1a18c))
* **Challenges:** new set_proof_tags helper method ([#820](https://github.com/openfoodfacts/open-prices/issues/820)) ([5f841c4](https://github.com/openfoodfacts/open-prices/commit/5f841c4f51bf2cf331e6ba2149d5056eabb19086))

## [1.75.0](https://github.com/openfoodfacts/open-prices/compare/v1.74.2...v1.75.0) (2025-04-27)


### Features

* **Challenges:** new tag property. return in the API ([#812](https://github.com/openfoodfacts/open-prices/issues/812)) ([a202e30](https://github.com/openfoodfacts/open-prices/commit/a202e306fbb04373fc27d11a1409f8eb05238607))
* **Challenges:** set the price tag on price create (if the price belongs to an ongoing challenge) ([#811](https://github.com/openfoodfacts/open-prices/issues/811)) ([66cb692](https://github.com/openfoodfacts/open-prices/commit/66cb6925b50700540a5766af570cbd4e71cb51ab))
* **Prices:** API: new filter by tags (contains) ([#813](https://github.com/openfoodfacts/open-prices/issues/813)) ([2a16f59](https://github.com/openfoodfacts/open-prices/commit/2a16f597426ae380349be0dd11c1ba2c02573e18))
* **Prices:** new tags field (arrayfield) ([#807](https://github.com/openfoodfacts/open-prices/issues/807)) ([96fb506](https://github.com/openfoodfacts/open-prices/commit/96fb506690fcaafaee843172458ce23d33e12442))


### Technical

* **Challenges:** new is_ongoing queryset ([bd1395e](https://github.com/openfoodfacts/open-prices/commit/bd1395e6475682c4404416727ce74385a26df90a))
* **Challenges:** new Price property to check if it belongs in a given challenge ([#810](https://github.com/openfoodfacts/open-prices/issues/810)) ([9451796](https://github.com/openfoodfacts/open-prices/commit/9451796548c078c47f172ba788504d53232e78f4))
* **Challenges:** new Price queryset to filter on the ones part of a challenge ([#808](https://github.com/openfoodfacts/open-prices/issues/808)) ([df6830d](https://github.com/openfoodfacts/open-prices/commit/df6830d2795cab5f5f08610b5e5eec5d916c228a))
* **Challenges:** new set_price_tags helper method ([#815](https://github.com/openfoodfacts/open-prices/issues/815)) ([9a4f337](https://github.com/openfoodfacts/open-prices/commit/9a4f337c4e56b6920c3c3984cd643e6328cdebcf))
* **Prices:** new has_tag queryset ([#814](https://github.com/openfoodfacts/open-prices/issues/814)) ([d5e264f](https://github.com/openfoodfacts/open-prices/commit/d5e264fbfcba797830750eb2ffc3799eff75c8cf))

## [1.74.2](https://github.com/openfoodfacts/open-prices/compare/v1.74.1...v1.74.2) (2025-04-20)


### Technical

* **Challenges:** move 'status' to a property (instead of a field) ([#803](https://github.com/openfoodfacts/open-prices/issues/803)) ([1369fb6](https://github.com/openfoodfacts/open-prices/commit/1369fb6e11a5f43a4e060a557f1c70b1f535d5c5))

## [1.74.1](https://github.com/openfoodfacts/open-prices/compare/v1.74.0...v1.74.1) (2025-04-18)


### Technical

* **API:** Prices: allow multiple (overlap) filter on product categories_tags field ([#799](https://github.com/openfoodfacts/open-prices/issues/799)) ([9fd1d28](https://github.com/openfoodfacts/open-prices/commit/9fd1d284b6e6697fa728a114dc9d06fdb65dc6c8))

## [1.74.0](https://github.com/openfoodfacts/open-prices/compare/v1.73.0...v1.74.0) (2025-04-10)


### Features

* **Receipt Item:** script to match historical ReceiptItem with their prices ([#788](https://github.com/openfoodfacts/open-prices/issues/788)) ([d7a0421](https://github.com/openfoodfacts/open-prices/commit/d7a0421c65b0609a5f504302166b6fcc0af27c62))


### Bug Fixes

* **Prices:** Allow 3 decimals on the receipt_quantity field ([#795](https://github.com/openfoodfacts/open-prices/issues/795)) ([eb23a0b](https://github.com/openfoodfacts/open-prices/commit/eb23a0bbd847f42e8fa02831dd327182821bb184))

## [1.73.0](https://github.com/openfoodfacts/open-prices/compare/v1.72.0...v1.73.0) (2025-03-30)


### Features

* **ProofMl:** Added ReceiptItem model and API ([#778](https://github.com/openfoodfacts/open-prices/issues/778)) ([fc22a1c](https://github.com/openfoodfacts/open-prices/commit/fc22a1c687d51137c4667478494237bfd9ce972d))


### Technical

* **docs:** create dotenv example file, ignore the local one ([#784](https://github.com/openfoodfacts/open-prices/issues/784)) ([f55299b](https://github.com/openfoodfacts/open-prices/commit/f55299bbf8fdb82c0a30264877de1ab9f5f15ec0))
* **docs:** revert [#784](https://github.com/openfoodfacts/open-prices/issues/784) (create dotenv example file, ignore the local one) ([#787](https://github.com/openfoodfacts/open-prices/issues/787)) ([3918972](https://github.com/openfoodfacts/open-prices/commit/3918972db92edf16cee3480d6bd681d558980070))
* Move match_decimal_with_float to common utils. Add tests ([2f55f53](https://github.com/openfoodfacts/open-prices/commit/2f55f534e7c4e94278ea61dc25a944c88c7107f0))
* **Price tags:** matching script: fix script for category_tag. add tests ([#786](https://github.com/openfoodfacts/open-prices/issues/786)) ([9783439](https://github.com/openfoodfacts/open-prices/commit/9783439f584af7ea149ee8de3a825f75a6dd3102))

## [1.72.0](https://github.com/openfoodfacts/open-prices/compare/v1.71.1...v1.72.0) (2025-03-23)


### Features

* **Prices:** API: new filter on `kind` ([#777](https://github.com/openfoodfacts/open-prices/issues/777)) ([5edfb71](https://github.com/openfoodfacts/open-prices/commit/5edfb71ee497c1d3e79470031f361da2fae12b18))
* **Proofs:** API: new filter on `kind` ([#776](https://github.com/openfoodfacts/open-prices/issues/776)) ([308d49b](https://github.com/openfoodfacts/open-prices/commit/308d49b56a27da491c12b8c6c9c91cf000174ba5))
* **Users:** new price count per type (product or category) ([#771](https://github.com/openfoodfacts/open-prices/issues/771)) ([4160eea](https://github.com/openfoodfacts/open-prices/commit/4160eeaedabbb26ab355c1df1963252295686581))


### Technical

* **Auth:** Drop invalid json parser from post api ([#769](https://github.com/openfoodfacts/open-prices/issues/769)) ([8dc930e](https://github.com/openfoodfacts/open-prices/commit/8dc930e1a4d81c8404ef4d5840b7024e37efc6db))
* **Prices:** rename type_group to kind (community & consumption) ([#775](https://github.com/openfoodfacts/open-prices/issues/775)) ([5461b99](https://github.com/openfoodfacts/open-prices/commit/5461b998029f6d124177abf07092979d7156cc78))
* **Proofs:** rename type_group to kind (community & consumption) ([#774](https://github.com/openfoodfacts/open-prices/issues/774)) ([c298144](https://github.com/openfoodfacts/open-prices/commit/c298144d5311f3e29b44a87d5ea3120371861d34))
* **Proofs:** take owner_consumption into account to differentiate community & consumption ([#773](https://github.com/openfoodfacts/open-prices/issues/773)) ([1ffb7e0](https://github.com/openfoodfacts/open-prices/commit/1ffb7e0a98d39e680b32716a5fa830f8d7414e32))

## [1.71.1](https://github.com/openfoodfacts/open-prices/compare/v1.71.0...v1.71.1) (2025-03-22)


### Technical

* **deps:** Update django-related packages ([#768](https://github.com/openfoodfacts/open-prices/issues/768)) ([3dbc5d1](https://github.com/openfoodfacts/open-prices/commit/3dbc5d1df68f270375b007833f81164e73196ef7))
* **Proofs:** API: allow multiple filters on `type` ([#766](https://github.com/openfoodfacts/open-prices/issues/766)) ([2085158](https://github.com/openfoodfacts/open-prices/commit/2085158b4cfa526279603de7d15b6f1b80c9c7a0))

## [1.71.0](https://github.com/openfoodfacts/open-prices/compare/v1.70.0...v1.71.0) (2025-03-18)


### Features

* **Moderation:** script to remove Products (and their prices) with invalid barcodes ([#761](https://github.com/openfoodfacts/open-prices/issues/761)) ([b39ea42](https://github.com/openfoodfacts/open-prices/commit/b39ea4215a00c7e0607973fb358e6c3784fb3043))


### Technical

* **PriceTags:** new FK to link to the proof_prediction ([#763](https://github.com/openfoodfacts/open-prices/issues/763)) ([02ecb0e](https://github.com/openfoodfacts/open-prices/commit/02ecb0e228d49344ed1466dd36825efe98bd7e43))

## [1.70.0](https://github.com/openfoodfacts/open-prices/compare/v1.69.0...v1.70.0) (2025-03-17)


### Features

* **Challenges:** add a new `status` field (read-only, calculated) ([#759](https://github.com/openfoodfacts/open-prices/issues/759)) ([c3880ba](https://github.com/openfoodfacts/open-prices/commit/c3880ba250de1181b5e21cacaead052887c49c0b))
* **Challenges:** basic model and API endpoint ([#758](https://github.com/openfoodfacts/open-prices/issues/758)) ([48c4348](https://github.com/openfoodfacts/open-prices/commit/48c4348c2af063db2bd38c61c2660c81f8587364))


### Technical

* **API:** better indicate which endpoints require authentication ([#754](https://github.com/openfoodfacts/open-prices/issues/754)) ([3659f8b](https://github.com/openfoodfacts/open-prices/commit/3659f8b4055dfeb6f2a32c16fee19060fd3e3668))

## [1.69.0](https://github.com/openfoodfacts/open-prices/compare/v1.68.1...v1.69.0) (2025-03-08)


### Features

* **Prices:** new owner_comment field ([#747](https://github.com/openfoodfacts/open-prices/issues/747)) ([2443716](https://github.com/openfoodfacts/open-prices/commit/24437165299abe9b35a8c040ac365cc407e3589f))
* **Proofs:** new owner_comment field ([#748](https://github.com/openfoodfacts/open-prices/issues/748)) ([04672c7](https://github.com/openfoodfacts/open-prices/commit/04672c73138c7ae4299c7410038e6886d48a4eba))
* **Proofs:** new owner_consumption field ([#750](https://github.com/openfoodfacts/open-prices/issues/750)) ([9349374](https://github.com/openfoodfacts/open-prices/commit/934937428804003903993f25c803ac2db5812f93))
* **Users:** new price count on owned (and not owned) proofs ([#744](https://github.com/openfoodfacts/open-prices/issues/744)) ([0e56244](https://github.com/openfoodfacts/open-prices/commit/0e56244c03c02d550f853d96c8ba4df00833c37b))


### Technical

* **API:** custom paginated response schema ([#751](https://github.com/openfoodfacts/open-prices/issues/751)) ([eb719a3](https://github.com/openfoodfacts/open-prices/commit/eb719a32f76a65b48937445e12d2984e371f9564))
* **API:** set default size to 10. and limit max size to 100 ([#752](https://github.com/openfoodfacts/open-prices/issues/752)) ([7f0434b](https://github.com/openfoodfacts/open-prices/commit/7f0434b87e4b5b82fc7398239907bf7a4ce8de99))
* **Users:** rename stat field to price_not_owned_in_proof_owned_count. ref [#744](https://github.com/openfoodfacts/open-prices/issues/744) ([8f70777](https://github.com/openfoodfacts/open-prices/commit/8f707771cd65bb89a4139f6c9ca894cb6460d02c))

## [1.68.1](https://github.com/openfoodfacts/open-prices/compare/v1.68.0...v1.68.1) (2025-03-04)


### Bug Fixes

* **Proofs:** allow updating the receipt_online_delivery_costs field. ref [#724](https://github.com/openfoodfacts/open-prices/issues/724) ([49fb711](https://github.com/openfoodfacts/open-prices/commit/49fb711e530de64f8cd9f4f0dec60eb39542712f))

## [1.68.0](https://github.com/openfoodfacts/open-prices/compare/v1.67.0...v1.68.0) (2025-03-02)


### Features

* **Prices:** API: new filter on proof type ([#741](https://github.com/openfoodfacts/open-prices/issues/741)) ([a41c868](https://github.com/openfoodfacts/open-prices/commit/a41c868bafd445ffc52316a87bc7f66e8662a923))
* **Stats:** new price_location_country_count field ([#740](https://github.com/openfoodfacts/open-prices/issues/740)) ([94fb106](https://github.com/openfoodfacts/open-prices/commit/94fb1064a0d89cb760c144fea4fa34873561a5dd))
* **Stats:** new price_year_count field ([#738](https://github.com/openfoodfacts/open-prices/issues/738)) ([16e0e59](https://github.com/openfoodfacts/open-prices/commit/16e0e59556b3fa7bd5c40de8b1b16736c93a5424))

## [1.67.0](https://github.com/openfoodfacts/open-prices/compare/v1.66.0...v1.67.0) (2025-03-01)


### Features

* **Stats:** new Price & Proof counts per source ([#736](https://github.com/openfoodfacts/open-prices/issues/736)) ([c3352bd](https://github.com/openfoodfacts/open-prices/commit/c3352bd90104045c0f2ad67979a1d6158eefb0f7))


### Technical

* **GDPR:** Improve script (fixes for Carrefour, Auchan) ([#731](https://github.com/openfoodfacts/open-prices/issues/731)) ([509dad6](https://github.com/openfoodfacts/open-prices/commit/509dad6578fb473e8fc196e006767c3b382aa347))

## [1.66.0](https://github.com/openfoodfacts/open-prices/compare/v1.65.1...v1.66.0) (2025-02-23)


### Features

* **Prices:** Stats: new community & consumption counts ([#728](https://github.com/openfoodfacts/open-prices/issues/728)) ([5320afc](https://github.com/openfoodfacts/open-prices/commit/5320afc6004f0714d20dcfe1bd8a58a4f3fd028d))
* **Proofs:** new receipt_online_delivery_costs field ([#724](https://github.com/openfoodfacts/open-prices/issues/724)) ([e2d56d4](https://github.com/openfoodfacts/open-prices/commit/e2d56d4ae3000f017c378ab3af862fda96ec167b))
* **Proofs:** Stats: new community & consumption counts ([#725](https://github.com/openfoodfacts/open-prices/issues/725)) ([f9960d0](https://github.com/openfoodfacts/open-prices/commit/f9960d0c86d0168172628a5db7ce4b25185c345d))
* **Users:** new price counts per community & consumption type groups ([#729](https://github.com/openfoodfacts/open-prices/issues/729)) ([5431923](https://github.com/openfoodfacts/open-prices/commit/54319239e8a4755f947d09bd481ad5085597ce99))
* **Users:** new proof counts per community & consumption type groups ([#730](https://github.com/openfoodfacts/open-prices/issues/730)) ([ccf25e8](https://github.com/openfoodfacts/open-prices/commit/ccf25e8e2024c0b37ebad1d7820a99ba47636226))


### Bug Fixes

* **Proofs:** Stats: fix typo in proof_type_group_community_count calculation. ref [#725](https://github.com/openfoodfacts/open-prices/issues/725) ([e25ae64](https://github.com/openfoodfacts/open-prices/commit/e25ae64e784aad9f9333fcba1e107f8314c4451e))


### Technical

* **Prices:** add a new discount_type: Second hand ([#722](https://github.com/openfoodfacts/open-prices/issues/722)) ([ae6782f](https://github.com/openfoodfacts/open-prices/commit/ae6782f05c3629778de279345c84502b9f2ac05b))
* **Proofs:** rename some constants, introduce GROUP_COMMUNITY & GROUP_CONSUMPTION ([#726](https://github.com/openfoodfacts/open-prices/issues/726)) ([4d3799b](https://github.com/openfoodfacts/open-prices/commit/4d3799b6b2cdd3e37f3a99e012a2814153df39b5))

## [1.65.1](https://github.com/openfoodfacts/open-prices/compare/v1.65.0...v1.65.1) (2025-02-22)


### Bug Fixes

* **Proofs:** ML: fix typo in gemini result. ref [#718](https://github.com/openfoodfacts/open-prices/issues/718) ([e133216](https://github.com/openfoodfacts/open-prices/commit/e1332167aac9ac63c531d2cb7059c77f5ec88d01))

## [1.65.0](https://github.com/openfoodfacts/open-prices/compare/v1.64.0...v1.65.0) (2025-02-22)


### Features

* **Proofs:** ML: receipt content extraction ([#715](https://github.com/openfoodfacts/open-prices/issues/715)) ([11dad87](https://github.com/openfoodfacts/open-prices/commit/11dad873450ece30a6d560bc7041b9495979b33b))


### Technical

* **API:** return proof/price/location source field ([#719](https://github.com/openfoodfacts/open-prices/issues/719)) ([5a6cb3e](https://github.com/openfoodfacts/open-prices/commit/5a6cb3ed392a9351b8ab2ee21894b7962c5e07c3))
* **Prices:** Stats: new stat with_discount count ([#716](https://github.com/openfoodfacts/open-prices/issues/716)) ([d05320f](https://github.com/openfoodfacts/open-prices/commit/d05320fde7a9444c2cc257bcbff8246594e1378f))
* **Proofs:** ML: move some config to a dedicated google.py file ([#718](https://github.com/openfoodfacts/open-prices/issues/718)) ([3f4da4c](https://github.com/openfoodfacts/open-prices/commit/3f4da4c359941a461badce3161587def3d019ff3))

## [1.64.0](https://github.com/openfoodfacts/open-prices/compare/v1.63.0...v1.64.0) (2025-02-20)


### Features

* **Prices:** new `discount_type` field with a list of choices ([#711](https://github.com/openfoodfacts/open-prices/issues/711)) ([521dc19](https://github.com/openfoodfacts/open-prices/commit/521dc1922258a7059934bd44b412163729d4ab3c))


### Technical

* fix deploy proxy host ([#714](https://github.com/openfoodfacts/open-prices/issues/714)) ([c3da43f](https://github.com/openfoodfacts/open-prices/commit/c3da43f7939b3f24e7dc6422c41a022e3840cfb8))

## [1.63.0](https://github.com/openfoodfacts/open-prices/compare/v1.62.3...v1.63.0) (2025-02-12)


### Features

* **Products:** Stats: new counts per source (OxF flavors) ([#708](https://github.com/openfoodfacts/open-prices/issues/708)) ([3ad9f6b](https://github.com/openfoodfacts/open-prices/commit/3ad9f6b56cfa102f9848c333803ffcdca8683424))


### Technical

* **Price tags:** Make ready_for_price_tag_validation field editable by user ([#710](https://github.com/openfoodfacts/open-prices/issues/710)) ([62248a6](https://github.com/openfoodfacts/open-prices/commit/62248a6265c9fa8e1c1f11439aada7aca3d4972c))

## [1.62.3](https://github.com/openfoodfacts/open-prices/compare/v1.62.2...v1.62.3) (2025-02-05)


### Technical

* **Product sync:** add settings to opt-in to OxF daily syncs ([#705](https://github.com/openfoodfacts/open-prices/issues/705)) ([114e448](https://github.com/openfoodfacts/open-prices/commit/114e448eddc969ad3ccf3ebcf21258ba6fc64ac7))
* **Product sync:** disable OFF daily sync (now that we have Redis live updates) ([#707](https://github.com/openfoodfacts/open-prices/issues/707)) ([e81bace](https://github.com/openfoodfacts/open-prices/commit/e81bace82c599df606a78b37d3decb9057317189))

## [1.62.2](https://github.com/openfoodfacts/open-prices/compare/v1.62.1...v1.62.2) (2025-02-03)


### Technical

* **Price tags:** add a new status 'truncated' ([#702](https://github.com/openfoodfacts/open-prices/issues/702)) ([db6f4dc](https://github.com/openfoodfacts/open-prices/commit/db6f4dc6f15e87ad89bde05894846d6e831c56b4))

## [1.62.1](https://github.com/openfoodfacts/open-prices/compare/v1.62.0...v1.62.1) (2025-02-02)


### Technical

* **Price tags:** API: allow filtering by the new prediction_count field (gte & lte). ref [#695](https://github.com/openfoodfacts/open-prices/issues/695) ([512e875](https://github.com/openfoodfacts/open-prices/commit/512e87517d9dce064090839f0c22c88eac99b1a6))
* **Proofs:** API: allow filtering by the new prediction_count field (gte & lte). ref [#693](https://github.com/openfoodfacts/open-prices/issues/693) ([6539cf0](https://github.com/openfoodfacts/open-prices/commit/6539cf087f0604262dc9f7e06da127bae94c4890))

## [1.62.0](https://github.com/openfoodfacts/open-prices/compare/v1.61.0...v1.62.0) (2025-02-02)


### Features

* **Moderation:** script to remove Products with long barcodes ([#700](https://github.com/openfoodfacts/open-prices/issues/700)) ([33ff94d](https://github.com/openfoodfacts/open-prices/commit/33ff94d9ac14d57378092529c4038a70fb33f49f))
* **Products:** Stats: new location country count & price currency count ([#699](https://github.com/openfoodfacts/open-prices/issues/699)) ([3e9c58c](https://github.com/openfoodfacts/open-prices/commit/3e9c58cc6d6b0a6d03440257cfac95fa6b4b25c5))
* **Users:** Stats: new location country count & price currency count ([#698](https://github.com/openfoodfacts/open-prices/issues/698)) ([6834f9c](https://github.com/openfoodfacts/open-prices/commit/6834f9cb49c3ad04e4fd70db90c63dfc67ef9705))


### Technical

* **Stats:** New location country count & price currency count ([#696](https://github.com/openfoodfacts/open-prices/issues/696)) ([0e2f575](https://github.com/openfoodfacts/open-prices/commit/0e2f575699c7cdaee8ec8fcece76c0d2a2d48631))

## [1.61.0](https://github.com/openfoodfacts/open-prices/compare/v1.60.3...v1.61.0) (2025-02-02)


### Features

* **Price tags:** new prediction_count field (automatically incremented) ([#695](https://github.com/openfoodfacts/open-prices/issues/695)) ([f1a5884](https://github.com/openfoodfacts/open-prices/commit/f1a5884299b0fca8bde03bbf0891b8f1a3130a5f))
* **Proofs:** new prediction_count field (automatically incremented) ([#693](https://github.com/openfoodfacts/open-prices/issues/693)) ([8bbae67](https://github.com/openfoodfacts/open-prices/commit/8bbae67fa762d1734e82acb658eb888d7888ff51))


### Technical

* **Price tags:** API: allow filtering by the new prediction_count field. ref [#695](https://github.com/openfoodfacts/open-prices/issues/695) ([6c319be](https://github.com/openfoodfacts/open-prices/commit/6c319bea787753d3dc57800fac01ea7e3ca29df2))

## [1.60.3](https://github.com/openfoodfacts/open-prices/compare/v1.60.2...v1.60.3) (2025-01-26)


### Technical

* **Users:** allow anyone to query any user ([#689](https://github.com/openfoodfacts/open-prices/issues/689)) ([44e1179](https://github.com/openfoodfacts/open-prices/commit/44e1179a2663390ec9dd87e15dc35e03c2d63150))

## [1.60.2](https://github.com/openfoodfacts/open-prices/compare/v1.60.1...v1.60.2) (2025-01-19)


### Bug Fixes

* **Prices:** on price delete, also update any related PriceTag status ([#684](https://github.com/openfoodfacts/open-prices/issues/684)) ([2b46cbb](https://github.com/openfoodfacts/open-prices/commit/2b46cbbef4023931db5194138c56155547e7df39))

## [1.60.1](https://github.com/openfoodfacts/open-prices/compare/v1.60.0...v1.60.1) (2025-01-19)


### Bug Fixes

* **Proofs:** Run price tag prediction only on PRICE_TAG proofs ([#683](https://github.com/openfoodfacts/open-prices/issues/683)) ([4c10f86](https://github.com/openfoodfacts/open-prices/commit/4c10f86bca7880549eced8b7d0da682726be9648))


### Technical

* **Proofs:** Add test to make sure we don't run price_tag detection on RECEIPT proofs. ref [#683](https://github.com/openfoodfacts/open-prices/issues/683) ([c388e5b](https://github.com/openfoodfacts/open-prices/commit/c388e5bbb2ff2d23f780337a4c3490896c72e74e))
* **Proofs:** move OCR script in the ML file ([#679](https://github.com/openfoodfacts/open-prices/issues/679)) ([9268606](https://github.com/openfoodfacts/open-prices/commit/926860632f8696bf20cc5141a62e4888aee5808c))

## [1.60.0](https://github.com/openfoodfacts/open-prices/compare/v1.59.6...v1.60.0) (2025-01-12)


### Features

* **Prices:** API: allow editing category-related fields ([#677](https://github.com/openfoodfacts/open-prices/issues/677)) ([fc157a6](https://github.com/openfoodfacts/open-prices/commit/fc157a61241886001ffcb9aa713c0215be4b89b4))
* **Prices:** API: new filter on product categories_tags ([#676](https://github.com/openfoodfacts/open-prices/issues/676)) ([458089e](https://github.com/openfoodfacts/open-prices/commit/458089ec8c85648e4b08a91a3d6b64b6e209a584))

## [1.59.6](https://github.com/openfoodfacts/open-prices/compare/v1.59.5...v1.59.6) (2025-01-06)


### Technical

* **Price tags:** allow filter by created gte & lte. ref [#656](https://github.com/openfoodfacts/open-prices/issues/656) ([d26e39c](https://github.com/openfoodfacts/open-prices/commit/d26e39c85f8cd01d26c8a905397e1af0d208540a))

## [1.59.5](https://github.com/openfoodfacts/open-prices/compare/v1.59.4...v1.59.5) (2025-01-02)


### Bug Fixes

* **Prices:** fix validation error formatting when user is not allowed to add price on proof. ref [#568](https://github.com/openfoodfacts/open-prices/issues/568) ([79407c3](https://github.com/openfoodfacts/open-prices/commit/79407c3fe9c9c94d991391f39eaaa21a5b016049))
* **Stats:** fix User & Location stats after allowing any user to add prices on PRICE_TAG proofs ([#668](https://github.com/openfoodfacts/open-prices/issues/668)) ([2481f14](https://github.com/openfoodfacts/open-prices/commit/2481f1465b0988410b58782f8fe8ebe23aacc484))

## [1.59.4](https://github.com/openfoodfacts/open-prices/compare/v1.59.3...v1.59.4) (2025-01-01)


### Technical

* **Prices:** transform receipt_quantity field to Decimal ([#666](https://github.com/openfoodfacts/open-prices/issues/666)) ([c807dee](https://github.com/openfoodfacts/open-prices/commit/c807dee2ec8ce393d12880abcb837e0aec1f7c58))

## [1.59.3](https://github.com/openfoodfacts/open-prices/compare/v1.59.2...v1.59.3) (2024-12-31)


### Technical

* **Price tags:** matching script: try to match on price only ([#664](https://github.com/openfoodfacts/open-prices/issues/664)) ([76637dc](https://github.com/openfoodfacts/open-prices/commit/76637dcb4e5ab25b3728307cae5ed3326d45435a))
* **Products:** API: fix re-add ordering via unique_scans_n. Also add other scores. closes [#662](https://github.com/openfoodfacts/open-prices/issues/662) ([9f6e9b8](https://github.com/openfoodfacts/open-prices/commit/9f6e9b8ce446522e734f2070889c562b1721c224))

## [1.59.2](https://github.com/openfoodfacts/open-prices/compare/v1.59.1...v1.59.2) (2024-12-30)


### Technical

* **Price tags:** improve matching script: manage Carrefour barcodes ([#660](https://github.com/openfoodfacts/open-prices/issues/660)) ([c2f5717](https://github.com/openfoodfacts/open-prices/commit/c2f57176f241e961afa8cc39f2e664d652a85d3b))

## [1.59.1](https://github.com/openfoodfacts/open-prices/compare/v1.59.0...v1.59.1) (2024-12-30)


### Technical

* **API:** store query params app_platform & app_page in source field ([#658](https://github.com/openfoodfacts/open-prices/issues/658)) ([96215f4](https://github.com/openfoodfacts/open-prices/commit/96215f4460214e2d647bd7ab82039bdf3003f564))
* **Proofs:** API: allow filtering by ready_for_price_tag_validation field. ref [#656](https://github.com/openfoodfacts/open-prices/issues/656) ([0936ffb](https://github.com/openfoodfacts/open-prices/commit/0936ffbeb589218e65d474795ce136c48d80aa4b))

## [1.59.0](https://github.com/openfoodfacts/open-prices/compare/v1.58.1...v1.59.0) (2024-12-26)


### Features

* **Price tags:** new Proof.ready_for_price_tag_validation field to help filter the frontend UI ([#656](https://github.com/openfoodfacts/open-prices/issues/656)) ([67b4912](https://github.com/openfoodfacts/open-prices/commit/67b4912e1ef4bdbab8ce1185d3094bf723cc83f8))

## [1.58.1](https://github.com/openfoodfacts/open-prices/compare/v1.58.0...v1.58.1) (2024-12-23)


### Technical

* **Price tags:** fix stats. move constants. cleanup ([#653](https://github.com/openfoodfacts/open-prices/issues/653)) ([08d148f](https://github.com/openfoodfacts/open-prices/commit/08d148f84ea8039d869fca680d59b2c722943d25))
* **Price tags:** improve matching script (better manage decimal/float). ref [#650](https://github.com/openfoodfacts/open-prices/issues/650) ([e0e64b3](https://github.com/openfoodfacts/open-prices/commit/e0e64b3af6260766e0cb5d0b78d449f98488d841))
* **Products:** API: send source_last_synced field as well. ref [#551](https://github.com/openfoodfacts/open-prices/issues/551) ([a2bb472](https://github.com/openfoodfacts/open-prices/commit/a2bb472d4ec15d539daa6f88a22de47f028a84f3))
* **Stats:** new PriceTag stats ([#652](https://github.com/openfoodfacts/open-prices/issues/652)) ([4643706](https://github.com/openfoodfacts/open-prices/commit/46437066f0682bff9ef19df92d6e055f9445c594))

## [1.58.0](https://github.com/openfoodfacts/open-prices/compare/v1.57.0...v1.58.0) (2024-12-22)


### Features

* **Price tags:** script to match historical PriceTag with their prices ([#650](https://github.com/openfoodfacts/open-prices/issues/650)) ([44fbf2e](https://github.com/openfoodfacts/open-prices/commit/44fbf2e4759ef585df6ab0ca9deb71fdbe53b3c9))


### Bug Fixes

* **Gemini:** rename url to use hyphens instead of underscores. ref [#569](https://github.com/openfoodfacts/open-prices/issues/569) ([433011d](https://github.com/openfoodfacts/open-prices/commit/433011d17371c90c577d0f9b3ec46690a0064d5a))
* process one image at a time with Gemini ([#648](https://github.com/openfoodfacts/open-prices/issues/648)) ([e0c251b](https://github.com/openfoodfacts/open-prices/commit/e0c251b4f60c51f1cd63c84c1adc5648a872f37d))

## [1.57.0](https://github.com/openfoodfacts/open-prices/compare/v1.56.6...v1.57.0) (2024-12-21)


### Features

* **ProofMl:** extract product_name and suggest ean-13 barcodes ([#646](https://github.com/openfoodfacts/open-prices/issues/646)) ([f3b670f](https://github.com/openfoodfacts/open-prices/commit/f3b670f5cc6a4065f35513e7a2dede7c3133dedb))


### Technical

* **Price tags:** API: allow ordering by proof_id. ref [#628](https://github.com/openfoodfacts/open-prices/issues/628) ([c68f680](https://github.com/openfoodfacts/open-prices/commit/c68f68091ff268d8bd6f9687ecfc5f2d270f4613))
* **Products:** API: allow ordering by all count fields. ref [#445](https://github.com/openfoodfacts/open-prices/issues/445) ([ca7bb76](https://github.com/openfoodfacts/open-prices/commit/ca7bb76710478d58e34f13fefdaf41287afc5f02))

## [1.56.6](https://github.com/openfoodfacts/open-prices/compare/v1.56.5...v1.56.6) (2024-12-20)


### Bug Fixes

* add a command to extract from Gemini from price tag without prediction ([#644](https://github.com/openfoodfacts/open-prices/issues/644)) ([06216c5](https://github.com/openfoodfacts/open-prices/commit/06216c5ccee44533efd5c5dd3460879c36512e95))

## [1.56.5](https://github.com/openfoodfacts/open-prices/compare/v1.56.4...v1.56.5) (2024-12-20)


### Bug Fixes

* fix bug in image.thumbnail call ([#642](https://github.com/openfoodfacts/open-prices/issues/642)) ([1566464](https://github.com/openfoodfacts/open-prices/commit/15664640b57d78f2fb2f3757a2f2daf0056c2556))

## [1.56.4](https://github.com/openfoodfacts/open-prices/compare/v1.56.3...v1.56.4) (2024-12-20)


### Bug Fixes

* add more raw categories to gemini ([#638](https://github.com/openfoodfacts/open-prices/issues/638)) ([07266f8](https://github.com/openfoodfacts/open-prices/commit/07266f8ea858513b989f7bd62d79ef9316800716))
* Improve gemini processing ([#641](https://github.com/openfoodfacts/open-prices/issues/641)) ([df5ce6e](https://github.com/openfoodfacts/open-prices/commit/df5ce6efb00c17da21de018c6aee4ae572183a34))

## [1.56.3](https://github.com/openfoodfacts/open-prices/compare/v1.56.2...v1.56.3) (2024-12-19)


### Technical

* **Price tags:** API: add filter by proof__owner. ref [#628](https://github.com/openfoodfacts/open-prices/issues/628) ([5fd45df](https://github.com/openfoodfacts/open-prices/commit/5fd45dfda6a911bec5d39eed24d96f52deb55292))
* **Price tags:** API: send proof location for context. ref [#628](https://github.com/openfoodfacts/open-prices/issues/628) ([b1cb613](https://github.com/openfoodfacts/open-prices/commit/b1cb6135878263a895860d66236fecd4c4dd7bfc))

## [1.56.2](https://github.com/openfoodfacts/open-prices/compare/v1.56.1...v1.56.2) (2024-12-18)


### Technical

* **Prices:** API: add filtering by type ([fed3214](https://github.com/openfoodfacts/open-prices/commit/fed321494536caf4fa40715497b3b8c4de3d168a))

## [1.56.1](https://github.com/openfoodfacts/open-prices/compare/v1.56.0...v1.56.1) (2024-12-18)


### Bug Fixes

* don't create price tags for proofs.type != PRICE_TAG ([#632](https://github.com/openfoodfacts/open-prices/issues/632)) ([c40f9ae](https://github.com/openfoodfacts/open-prices/commit/c40f9ae25aa58fa6ee4da4e79abfa929dfbcb354))

## [1.56.0](https://github.com/openfoodfacts/open-prices/compare/v1.55.1...v1.56.0) (2024-12-18)


### Features

* add `price_tag` table and routes ([#628](https://github.com/openfoodfacts/open-prices/issues/628)) ([fe3f745](https://github.com/openfoodfacts/open-prices/commit/fe3f74529f902ec5b74608469098f3e916f0d06a))
* create price tags from the object detector model ([#629](https://github.com/openfoodfacts/open-prices/issues/629)) ([a0c4741](https://github.com/openfoodfacts/open-prices/commit/a0c4741ab5b50a557c71e01d9fb3f5dbc14ecdbf))
* improve gemini processing ([#631](https://github.com/openfoodfacts/open-prices/issues/631)) ([8263e00](https://github.com/openfoodfacts/open-prices/commit/8263e00def466242b80004ae454b55ad16e7c0a0))
* save Gemini prediction in `price_tag_predictions` table ([#630](https://github.com/openfoodfacts/open-prices/issues/630)) ([39d3c25](https://github.com/openfoodfacts/open-prices/commit/39d3c259ac62f2f3f0e681d0ded864dc22b5b3de))


### Bug Fixes

* fix script that runs ML models for proofs without predictions ([#627](https://github.com/openfoodfacts/open-prices/issues/627)) ([c825d2c](https://github.com/openfoodfacts/open-prices/commit/c825d2c23aed60dc180861df0130b4f325bb3463))


### Technical

* pass ENVIRONMENT envvar to services ([#625](https://github.com/openfoodfacts/open-prices/issues/625)) ([59f9cd6](https://github.com/openfoodfacts/open-prices/commit/59f9cd606b2d16fb5c0613f2d35194e066b901ed))
* update redis default stream name ([824a389](https://github.com/openfoodfacts/open-prices/commit/824a3895ecd058b6539ef8e5d99f016a1de8bbbb))

## [1.55.1](https://github.com/openfoodfacts/open-prices/compare/v1.55.0...v1.55.1) (2024-12-12)


### Bug Fixes

* create a product if needed after a redis update event ([#622](https://github.com/openfoodfacts/open-prices/issues/622)) ([66010fe](https://github.com/openfoodfacts/open-prices/commit/66010fe64d88943d5729fdd17cf430d828ec2cab))
* remove legacy log message ([267568e](https://github.com/openfoodfacts/open-prices/commit/267568ebe870db409f1092b1011ba13502deb6e2))

## [1.55.0](https://github.com/openfoodfacts/open-prices/compare/v1.54.0...v1.55.0) (2024-12-12)


### Features

* listen to updates from Product Opener using Redis ([#618](https://github.com/openfoodfacts/open-prices/issues/618)) ([9e4d326](https://github.com/openfoodfacts/open-prices/commit/9e4d326b023c6bb1445b8735490c7920b6c8fd89))


### Technical

* enable fetching product updates from Redis ([#621](https://github.com/openfoodfacts/open-prices/issues/621)) ([3a81968](https://github.com/openfoodfacts/open-prices/commit/3a81968979841cb72ce4acbe4d3a7833d3648f0a))

## [1.54.0](https://github.com/openfoodfacts/open-prices/compare/v1.53.0...v1.54.0) (2024-12-11)


### Features

* run and save price tag detections in `proof_predictions` table ([#614](https://github.com/openfoodfacts/open-prices/issues/614)) ([62ecaab](https://github.com/openfoodfacts/open-prices/commit/62ecaab061dfff3ba82ee1885b7565db0966dbcc))
* **Shop import:** new script to upload prices from a shop csv ([#574](https://github.com/openfoodfacts/open-prices/issues/574)) ([7ec2eda](https://github.com/openfoodfacts/open-prices/commit/7ec2edac6039b32d0cc2cfbbd4bc9c6e29fca4f0))


### Bug Fixes

* fix bug in directory selection for proof image ([#616](https://github.com/openfoodfacts/open-prices/issues/616)) ([b32b5cf](https://github.com/openfoodfacts/open-prices/commit/b32b5cf65c6c2228b6517768c813a5e4c2dee5d4))
* use openfoodfacts.ml module for proof classification ([#613](https://github.com/openfoodfacts/open-prices/issues/613)) ([8eb37e6](https://github.com/openfoodfacts/open-prices/commit/8eb37e64b24cdd37599bad41bd20d87f07d22218))

## [1.53.0](https://github.com/openfoodfacts/open-prices/compare/v1.52.0...v1.53.0) (2024-12-06)


### Features

* **API:** allow adding prices on proofs not owned (only PRICE_TAG proofs) ([#609](https://github.com/openfoodfacts/open-prices/issues/609)) ([071fad0](https://github.com/openfoodfacts/open-prices/commit/071fad0b25093659dfa4e8977403ea3d04cdd1cd))
* **API:** Allow anonymous users to upload proofs ([#607](https://github.com/openfoodfacts/open-prices/issues/607)) ([0c68bf8](https://github.com/openfoodfacts/open-prices/commit/0c68bf877266c3e328189e276ba19498c764e46a))
* return proof predictions in `GET /api/v1/proof` route ([#601](https://github.com/openfoodfacts/open-prices/issues/601)) ([42f1c5e](https://github.com/openfoodfacts/open-prices/commit/42f1c5ee5b7460d41b5083455f82d6ea5e4ca2dc))


### Bug Fixes

* don't try to classify with the image classifier .bin files ([#604](https://github.com/openfoodfacts/open-prices/issues/604)) ([0ecca7b](https://github.com/openfoodfacts/open-prices/commit/0ecca7beb6be10e7556057d884a2b8ce63776e75))


### Technical

* **API:** allow anyone to access proof data ([#606](https://github.com/openfoodfacts/open-prices/issues/606)) ([1b4dcb5](https://github.com/openfoodfacts/open-prices/commit/1b4dcb5659262cd7c8f18c1fa68a5f3b29238272))
* **API:** only return proof.predictions in detail endpoint ([#605](https://github.com/openfoodfacts/open-prices/issues/605)) ([81f7f0f](https://github.com/openfoodfacts/open-prices/commit/81f7f0f3e1a218330b8ae3d3761c53eafd51b1b5))
* Update github-projects.yml ([e4bfe68](https://github.com/openfoodfacts/open-prices/commit/e4bfe683705ff3ed410d6d97000cbd86cd2d7dda))

## [1.52.0](https://github.com/openfoodfacts/open-prices/compare/v1.51.0...v1.52.0) (2024-12-05)


### Features

* save proof prediction for all proofs in a new table ([#588](https://github.com/openfoodfacts/open-prices/issues/588)) ([cb1fb7a](https://github.com/openfoodfacts/open-prices/commit/cb1fb7ad6b97a08fafce77a53c6ad74488049f80))


### Bug Fixes

* fix run_ocr.py script ([#600](https://github.com/openfoodfacts/open-prices/issues/600)) ([4a98976](https://github.com/openfoodfacts/open-prices/commit/4a98976db7773372bf955505148e2806c84b7e48))


### Technical

* add command to run ML models on proofs without predictions ([#599](https://github.com/openfoodfacts/open-prices/issues/599)) ([32de49b](https://github.com/openfoodfacts/open-prices/commit/32de49b8c3ec556276eb36133e2ac9a88923a2f4))
* Add unit test for proof type detection ([#597](https://github.com/openfoodfacts/open-prices/issues/597)) ([0386cff](https://github.com/openfoodfacts/open-prices/commit/0386cff9d6a121bc8dd95b164e53cecba1dcdd13))
* enable ML predictions on prod & staging ([#596](https://github.com/openfoodfacts/open-prices/issues/596)) ([8d049aa](https://github.com/openfoodfacts/open-prices/commit/8d049aa0b2a842782ba5dcd3b6f12bdcbbbb7280))
* remove deprecated command for ssh-action ([#598](https://github.com/openfoodfacts/open-prices/issues/598)) ([28afbe7](https://github.com/openfoodfacts/open-prices/commit/28afbe7c79e94da58b5bc1c674ca8f6c751f5eb0))

## [1.51.0](https://github.com/openfoodfacts/open-prices/compare/v1.50.0...v1.51.0) (2024-12-03)


### Features

* **Location:** new brand & version fields (fetch & store from OSM) ([#591](https://github.com/openfoodfacts/open-prices/issues/591)) ([63dc620](https://github.com/openfoodfacts/open-prices/commit/63dc620710f86c6c03d582f6eee60cd1a71ba681))
* **Location:** script to fill in OSM brand & version ([#592](https://github.com/openfoodfacts/open-prices/issues/592)) ([ea29002](https://github.com/openfoodfacts/open-prices/commit/ea2900279d14ad36ae2f6759ef2ae65cf36bcece))


### Bug Fixes

* **Location:** add try/catch & progress in OSM script. ref [#592](https://github.com/openfoodfacts/open-prices/issues/592) ([887b508](https://github.com/openfoodfacts/open-prices/commit/887b508dcd7e467d95b66739a1469f07bb70519a))


### Technical

* increase the number of gunicorn workers in production ([#582](https://github.com/openfoodfacts/open-prices/issues/582)) ([a922030](https://github.com/openfoodfacts/open-prices/commit/a9220306794ff584f9d886d9f3566dd8380bcc2b))

## [1.50.0](https://github.com/openfoodfacts/open-prices/compare/v1.49.0...v1.50.0) (2024-11-27)


### Features

* **Price:** new type field ([#578](https://github.com/openfoodfacts/open-prices/issues/578)) ([f6d189b](https://github.com/openfoodfacts/open-prices/commit/f6d189b85d1a69705d93fc136407ff7a9e56d282))


### Bug Fixes

* fix CSRF configuration ([#581](https://github.com/openfoodfacts/open-prices/issues/581)) ([5887073](https://github.com/openfoodfacts/open-prices/commit/5887073b79cfee91be928302b6ab22058a3c01d5))


### Technical

* **Admin:** add Price view. improve Location & Proof views. ([#580](https://github.com/openfoodfacts/open-prices/issues/580)) ([1a59b1e](https://github.com/openfoodfacts/open-prices/commit/1a59b1ebf80d230e22710ecb40bacfcccbfd054c))
* **GDPR:** improve Leclerc merge and price upload. ref [#213](https://github.com/openfoodfacts/open-prices/issues/213) ([978a401](https://github.com/openfoodfacts/open-prices/commit/978a401b99038417ba487dfbafe76eda4a40c867))

## [1.49.0](https://github.com/openfoodfacts/open-prices/compare/v1.48.0...v1.49.0) (2024-11-21)


### Features

* add CLI command to run OCR on past images ([#572](https://github.com/openfoodfacts/open-prices/issues/572)) ([2f6a94e](https://github.com/openfoodfacts/open-prices/commit/2f6a94e86c4d8c829ed35f0c1581e79b9e44f06e))


### Technical

* **proofs:** more features to OCR extraction ([#566](https://github.com/openfoodfacts/open-prices/issues/566)) ([b2e55be](https://github.com/openfoodfacts/open-prices/commit/b2e55bed1b73ba9d92b7d1551f0ba57fb4c9d062))

## [1.48.0](https://github.com/openfoodfacts/open-prices/compare/v1.47.1...v1.48.0) (2024-11-13)


### Features

* allow users to submit origin tags in their language ([#561](https://github.com/openfoodfacts/open-prices/issues/561)) ([2b867db](https://github.com/openfoodfacts/open-prices/commit/2b867dbdf78f49298cf339e981bd5bb8fcdc2378))
* **proofs:** New endpoint to extract price data from images (with Gemini) ([#557](https://github.com/openfoodfacts/open-prices/issues/557)) ([fa54a36](https://github.com/openfoodfacts/open-prices/commit/fa54a36f4276efc9b4539dd37b670e9a18a0b02d))


### Technical

* add CORS headers to data ([#564](https://github.com/openfoodfacts/open-prices/issues/564)) ([f145215](https://github.com/openfoodfacts/open-prices/commit/f145215b8fc595195c3fd3c2b618cac1c8aa3de2))

## [1.47.1](https://github.com/openfoodfacts/open-prices/compare/v1.47.0...v1.47.1) (2024-11-09)


### Technical

* **Locations:** keep only website_url domain ([#555](https://github.com/openfoodfacts/open-prices/issues/555)) ([cc5d589](https://github.com/openfoodfacts/open-prices/commit/cc5d589f2efd0c90727713f33385f6ed83933b9e))

## [1.47.0](https://github.com/openfoodfacts/open-prices/compare/v1.46.0...v1.47.0) (2024-11-08)


### Features

* allow users to submit category_tag with language prefix ([#548](https://github.com/openfoodfacts/open-prices/issues/548)) ([9aab15d](https://github.com/openfoodfacts/open-prices/commit/9aab15d82cd8146aa383efcef5e57b27558a87b9))
* **API:** on Location POST, return existing if duplicate ([#554](https://github.com/openfoodfacts/open-prices/issues/554)) ([d1efae6](https://github.com/openfoodfacts/open-prices/commit/d1efae6f6fe979e5118a49b13603c2573697d771))
* **locations:** new source field to store the app name & version ([#546](https://github.com/openfoodfacts/open-prices/issues/546)) ([a9188c9](https://github.com/openfoodfacts/open-prices/commit/a9188c9307327e4b4b1fa57e1f4ebb97be72a327))
* run OCR extraction on every new image ([#543](https://github.com/openfoodfacts/open-prices/issues/543)) ([77ed50b](https://github.com/openfoodfacts/open-prices/commit/77ed50bbaa3d4d19d4e67e3e716094af880b5679))
* **Sync:** fetch OFF obsolete products (25k items) ([#552](https://github.com/openfoodfacts/open-prices/issues/552)) ([badec8b](https://github.com/openfoodfacts/open-prices/commit/badec8b9f21430532987ac4ea1292c2557319f77))


### Bug Fixes

* add types to functions and improve docstring in proofs/utils.py ([#540](https://github.com/openfoodfacts/open-prices/issues/540)) ([506bc4a](https://github.com/openfoodfacts/open-prices/commit/506bc4a838347d08ebf0f86d1bda620caa35f88f))


### Technical

* add CORS headers to images ([#545](https://github.com/openfoodfacts/open-prices/issues/545)) ([bd3709a](https://github.com/openfoodfacts/open-prices/commit/bd3709ac4251882427d4b6c85914741433e60534))
* **proofs:** run OCR in post_save signal instead of create ([#549](https://github.com/openfoodfacts/open-prices/issues/549)) ([f3cfa79](https://github.com/openfoodfacts/open-prices/commit/f3cfa7967d7418a8a88a4fcfa6200c142f392b52))
* remove perform_create to simplify code ([2394940](https://github.com/openfoodfacts/open-prices/commit/2394940390fba31254d0db47bddf1dad81a535f0))
* update dependency openfoodfacts-python ([#550](https://github.com/openfoodfacts/open-prices/issues/550)) ([2f53957](https://github.com/openfoodfacts/open-prices/commit/2f53957d3b87a01e861a88fa27e6075d01a34f20))
* Update github-projects.yml ([d8d54d7](https://github.com/openfoodfacts/open-prices/commit/d8d54d74edca117012cf11dba6f3d071ea0ccf8a))

## [1.46.0](https://github.com/openfoodfacts/open-prices/compare/v1.45.1...v1.46.0) (2024-10-25)


### Features

* **API:** Allow updating Proof location fields ([#539](https://github.com/openfoodfacts/open-prices/issues/539)) ([8554eaf](https://github.com/openfoodfacts/open-prices/commit/8554eaf63777b2393c234302b86e8c30ca4fe050))
* **Proofs:** on update, also update proof prices ([#538](https://github.com/openfoodfacts/open-prices/issues/538)) ([d5481f2](https://github.com/openfoodfacts/open-prices/commit/d5481f2b138e825a087a789477f0b5fc027bb4ae))


### Technical

* **Proofs:** refactor method that updates proof fields from prices (1 instead of 3). ref [#481](https://github.com/openfoodfacts/open-prices/issues/481) ([e3b97f5](https://github.com/openfoodfacts/open-prices/commit/e3b97f543a700d93740483753efee1385fbc70a7))

## [1.45.1](https://github.com/openfoodfacts/open-prices/compare/v1.45.0...v1.45.1) (2024-10-23)


### Bug Fixes

* **GDPR:** Use unique location identifier instead of name ([bd681f1](https://github.com/openfoodfacts/open-prices/commit/bd681f17ca4455334571a5fb14318eac94fbe46d))


### Technical

* **API:** store app_version in Price & Proof source field ([#533](https://github.com/openfoodfacts/open-prices/issues/533)) ([bbfce93](https://github.com/openfoodfacts/open-prices/commit/bbfce93f6981cc71fb4bac6df7c8a87f417716e3))
* **GDPR:** Use new Price.receipt_quantity field. ref [#499](https://github.com/openfoodfacts/open-prices/issues/499) ([64fcd80](https://github.com/openfoodfacts/open-prices/commit/64fcd8058ae23cfdfcd26b66c8c92ffcc6cf57ff))

## [1.45.0](https://github.com/openfoodfacts/open-prices/compare/v1.44.3...v1.45.0) (2024-10-19)


### Features

* **Prices:** Allow adding new prices with a location_id ([#527](https://github.com/openfoodfacts/open-prices/issues/527)) ([99f16df](https://github.com/openfoodfacts/open-prices/commit/99f16dfa1e6d4573d8b7c9243384fdcffad3c194))
* **Prices:** new field to allow users to input the quantity bought ([#498](https://github.com/openfoodfacts/open-prices/issues/498)) ([857b813](https://github.com/openfoodfacts/open-prices/commit/857b813697e9ac5f7c8aa50cec769369de12b92e))
* **Proofs:** Allow adding new proofs with a location_id ([#528](https://github.com/openfoodfacts/open-prices/issues/528)) ([38e5599](https://github.com/openfoodfacts/open-prices/commit/38e5599931efe1aa6aa333028fc1b2a948c36b1f))
* **Proofs:** new fields to allow users to input the number of prices & total sum ([#497](https://github.com/openfoodfacts/open-prices/issues/497)) ([8a9aa50](https://github.com/openfoodfacts/open-prices/commit/8a9aa50d264fa4e792b3512bffa37ec869ed60e0))


### Bug Fixes

* **Prices:** init Price.receipt_quantity field in migration. ref [#498](https://github.com/openfoodfacts/open-prices/issues/498) ([1822b8d](https://github.com/openfoodfacts/open-prices/commit/1822b8d2e54a9c07905ff24242f9f93138b38acd))
* **Tests:** Remove proof images on test tearDown ([#529](https://github.com/openfoodfacts/open-prices/issues/529)) ([5805eea](https://github.com/openfoodfacts/open-prices/commit/5805eeadfd431e2bdc47b677861cbb7123f4cae5))


### Technical

* **Stats:** extra Proof type stats. new Location type stats ([#524](https://github.com/openfoodfacts/open-prices/issues/524)) ([411222b](https://github.com/openfoodfacts/open-prices/commit/411222be6d2da05ec3acb7a7948a6268c29b65d5))

## [1.44.3](https://github.com/openfoodfacts/open-prices/compare/v1.44.2...v1.44.3) (2024-10-13)


### Bug Fixes

* **Product sync:** Avoid setting None for missing fields. Use model default values instead ([#519](https://github.com/openfoodfacts/open-prices/issues/519)) ([e3ed44e](https://github.com/openfoodfacts/open-prices/commit/e3ed44e51f65110edfa51fdc740781274d092d6f))


### Technical

* **Product sync:** Build product dict identically if from sync or API. ref [#518](https://github.com/openfoodfacts/open-prices/issues/518) ([81766b0](https://github.com/openfoodfacts/open-prices/commit/81766b01cd7f26e66b9e57b10e8ebc661256c8eb))

## [1.44.2](https://github.com/openfoodfacts/open-prices/compare/v1.44.1...v1.44.2) (2024-10-11)


### Bug Fixes

* **Proofs:** Deny users to delete a proof with prices ([#517](https://github.com/openfoodfacts/open-prices/issues/517)) ([3b1ed29](https://github.com/openfoodfacts/open-prices/commit/3b1ed29e272afb13647ad14265953b4970f0e0b8))


### Technical

* **Proofs:** On proof delete, also remove its images. ref [#514](https://github.com/openfoodfacts/open-prices/issues/514) ([8360a06](https://github.com/openfoodfacts/open-prices/commit/8360a066a2901d30c34b01acbba74619eb1fe748))

## [1.44.1](https://github.com/openfoodfacts/open-prices/compare/v1.44.0...v1.44.1) (2024-10-09)


### Bug Fixes

* **Backups:** fix backup location. closes [#407](https://github.com/openfoodfacts/open-prices/issues/407) ([97ed9b2](https://github.com/openfoodfacts/open-prices/commit/97ed9b265bb059d9f0d9aed7cd71dedce29a4c7a))
* **Queue:** bump max_attempts to 2. ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([e83158b](https://github.com/openfoodfacts/open-prices/commit/e83158bd9a0c5999eaa22f85dc99f3025383f5e0))
* **Stats:** make sure to get all Product & Proof with prices when updating counts. ref [#492](https://github.com/openfoodfacts/open-prices/issues/492) & [#481](https://github.com/openfoodfacts/open-prices/issues/481) ([6f446b9](https://github.com/openfoodfacts/open-prices/commit/6f446b9a420725f1d4326b9ed6e65a64c91a99b1))

## [1.44.0](https://github.com/openfoodfacts/open-prices/compare/v1.43.1...v1.44.0) (2024-10-06)


### Features

* **Locations:** new type & website_url fields to start allowing ONLINE stores ([#446](https://github.com/openfoodfacts/open-prices/issues/446)) ([ce50c74](https://github.com/openfoodfacts/open-prices/commit/ce50c749a34690522c2dba218cba0f0f0dd43d58))
* **Users:** new /users/:user_id endpoint. Only for self ([#500](https://github.com/openfoodfacts/open-prices/issues/500)) ([665c44f](https://github.com/openfoodfacts/open-prices/commit/665c44fd2b5562efef815e8aaa4d0341e4eb73bb))


### Bug Fixes

* **Locations:** fix migration error. ref [#446](https://github.com/openfoodfacts/open-prices/issues/446) ([666c957](https://github.com/openfoodfacts/open-prices/commit/666c95706a32439efbeb8c1dc5d07c514009d362))


### Technical

* **Proofs:** Methods to update missing proof fields from prices ([#481](https://github.com/openfoodfacts/open-prices/issues/481)) ([ffe5e5a](https://github.com/openfoodfacts/open-prices/commit/ffe5e5a1889676faf73c48ed3df2189e16309057))
* **Stats:** simple script for top product stats (via API) ([#398](https://github.com/openfoodfacts/open-prices/issues/398)) ([14c6d39](https://github.com/openfoodfacts/open-prices/commit/14c6d3920583366e3bc122a7d870a1b8d5b5b9a2))

## [1.43.1](https://github.com/openfoodfacts/open-prices/compare/v1.43.0...v1.43.1) (2024-10-03)


### Bug Fixes

* **Proofs:** fix thumbnail generation for some JPEG images. ref [#486](https://github.com/openfoodfacts/open-prices/issues/486) ([a7f18e9](https://github.com/openfoodfacts/open-prices/commit/a7f18e9c33b2f87a04f47638b10d354899afc3fc))


### Technical

* **stats:** new Proof type stats. Rename Price type stats ([#496](https://github.com/openfoodfacts/open-prices/issues/496)) ([6401f80](https://github.com/openfoodfacts/open-prices/commit/6401f80caee1ec6fc1f31a9a4d3a7cc88774b809))

## [1.43.0](https://github.com/openfoodfacts/open-prices/compare/v1.42.0...v1.43.0) (2024-10-03)


### Features

* **products:** New Product.location_count field ([#489](https://github.com/openfoodfacts/open-prices/issues/489)) ([85cd11f](https://github.com/openfoodfacts/open-prices/commit/85cd11f7afcec627bb73d606679c0eca91ec313d))
* **products:** New Product.proof_count field ([#491](https://github.com/openfoodfacts/open-prices/issues/491)) ([f77ec80](https://github.com/openfoodfacts/open-prices/commit/f77ec803da4319225c13d9d83bdc2e86af63e7a7))
* **products:** New Product.user_count field ([#490](https://github.com/openfoodfacts/open-prices/issues/490)) ([459c6fc](https://github.com/openfoodfacts/open-prices/commit/459c6fc22febcc2764bbd865a6da1d0eadff2d99))
* **Proof:** generate image thumbnail (size 400) on create ([#486](https://github.com/openfoodfacts/open-prices/issues/486)) ([9f72de6](https://github.com/openfoodfacts/open-prices/commit/9f72de6349980a794eb15372db9c33a45c95e6a7))


### Bug Fixes

* **API:** Proofs: improve API documentation for upload ([#493](https://github.com/openfoodfacts/open-prices/issues/493)) ([0168a0f](https://github.com/openfoodfacts/open-prices/commit/0168a0fec6898c9633625e27a63757d66167281f))
* **locations:** fix count calculation when FK is null. ref [#420](https://github.com/openfoodfacts/open-prices/issues/420) ([a075918](https://github.com/openfoodfacts/open-prices/commit/a075918f4e9f3f58f28726a0ed25f36c2791cff4))
* **products:** fix update count CRON setup. ref [#492](https://github.com/openfoodfacts/open-prices/issues/492) ([7e0588b](https://github.com/openfoodfacts/open-prices/commit/7e0588bea0aac7b64b595a58e144d27024192f44))
* **users:** fix count calculation when FK is null. ref [#419](https://github.com/openfoodfacts/open-prices/issues/419) ([f2f6d9c](https://github.com/openfoodfacts/open-prices/commit/f2f6d9cdd915460517aa944d80ab2ce57483722d))


### Technical

* **Documentation:** Remove mention of /app. closes [#482](https://github.com/openfoodfacts/open-prices/issues/482) ([18f7083](https://github.com/openfoodfacts/open-prices/commit/18f7083dd684e20448e7c1f34acdf21ec12f621a))
* **products:** New weekly CRON to update Product counts ([#492](https://github.com/openfoodfacts/open-prices/issues/492)) ([dd9a239](https://github.com/openfoodfacts/open-prices/commit/dd9a2392ee6ced27f4b3742b415fdf91d859b4df))

## [1.42.0](https://github.com/openfoodfacts/open-prices/compare/v1.41.0...v1.42.0) (2024-10-02)


### Features

* **proofs:** new type SHOP_IMPORT to explicitly link shop-imported prices ([#485](https://github.com/openfoodfacts/open-prices/issues/485)) ([82da2b9](https://github.com/openfoodfacts/open-prices/commit/82da2b96331d08494e78da4457890e7e81ca5899))


### Technical

* launch vue.js app on / (instead of /app) ([#483](https://github.com/openfoodfacts/open-prices/issues/483)) ([1088f65](https://github.com/openfoodfacts/open-prices/commit/1088f65d9c3e1a32b8630197a740193d522a2742))

## [1.41.0](https://github.com/openfoodfacts/open-prices/compare/v1.40.0...v1.41.0) (2024-09-28)


### Features

* **API:** new /stats endpoint for TotalStats ([#476](https://github.com/openfoodfacts/open-prices/issues/476)) ([4f8384f](https://github.com/openfoodfacts/open-prices/commit/4f8384f0ef0c36541357bd85b23ec832647d93c4))
* **Stats:** new TotalStats model ([#475](https://github.com/openfoodfacts/open-prices/issues/475)) ([034025b](https://github.com/openfoodfacts/open-prices/commit/034025b58c07f2450215c50a779c88b42e5f43bd))


### Technical

* **locations:** add new count fields in API ordering settings. ref [#419](https://github.com/openfoodfacts/open-prices/issues/419) ([b02c480](https://github.com/openfoodfacts/open-prices/commit/b02c48008e397605e43901407e56e828120f1a2a))
* **stats:** add to admin, cleanup ([#479](https://github.com/openfoodfacts/open-prices/issues/479)) ([39866ac](https://github.com/openfoodfacts/open-prices/commit/39866ac386f4a27457c6c7c0837aa724dafedcdf))
* **stats:** New daily CRON to update TotalStats ([#478](https://github.com/openfoodfacts/open-prices/issues/478)) ([63f5a76](https://github.com/openfoodfacts/open-prices/commit/63f5a762c17c1f933d64dc027b584d0c32da4e9b))

## [1.40.0](https://github.com/openfoodfacts/open-prices/compare/v1.39.3...v1.40.0) (2024-09-27)


### Features

* **locations:** New Location.product_count field ([#470](https://github.com/openfoodfacts/open-prices/issues/470)) ([cebc523](https://github.com/openfoodfacts/open-prices/commit/cebc5236d9507263055c8c683e5e6c423ba24219))
* **locations:** New Location.proof_count field ([#468](https://github.com/openfoodfacts/open-prices/issues/468)) ([004af12](https://github.com/openfoodfacts/open-prices/commit/004af12e067df04d464f84762696fd8b9c9c099a))
* **locations:** New Location.user_count field ([#471](https://github.com/openfoodfacts/open-prices/issues/471)) ([be0c796](https://github.com/openfoodfacts/open-prices/commit/be0c7968838a283e08f98be5153e4029cbb0ac09))


### Technical

* **locations:** New weekly CRON to update Location counts ([#473](https://github.com/openfoodfacts/open-prices/issues/473)) ([07b1c4c](https://github.com/openfoodfacts/open-prices/commit/07b1c4ca3424bc885dcc5c9dfff179f6ea45a9c6))

## [1.39.3](https://github.com/openfoodfacts/open-prices/compare/v1.39.2...v1.39.3) (2024-09-24)


### Bug Fixes

* **Django:** set 2h long task timeout & retry. ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([87b6e21](https://github.com/openfoodfacts/open-prices/commit/87b6e21b1c20878de771b0d7cb3b52e47500f6b6))
* **Django:** split OFF product sync into 4 flavors. ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([4fab7b8](https://github.com/openfoodfacts/open-prices/commit/4fab7b8d0e5f6db8d9ab059f2d0f4ecbd58eb192))

## [1.39.2](https://github.com/openfoodfacts/open-prices/compare/v1.39.1...v1.39.2) (2024-09-23)


### Bug Fixes

* **Django:** fix daily DB backup task ([#461](https://github.com/openfoodfacts/open-prices/issues/461)) ([35cbb81](https://github.com/openfoodfacts/open-prices/commit/35cbb819b9469d2e7db1eb0a7b8e7129a732ae96))
* **Django:** tentative fix by removing task timeout. ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([c03af3c](https://github.com/openfoodfacts/open-prices/commit/c03af3c0a31c4e79044c6f208c3014a0ab8a92be))


### Technical

* **proofs:** extra API filtering (on date year & month, on empty location_id) ([99e88c0](https://github.com/openfoodfacts/open-prices/commit/99e88c0afabdc2a8f757a1961b1fc1fe6d641708))

## [1.39.1](https://github.com/openfoodfacts/open-prices/compare/v1.39.0...v1.39.1) (2024-09-23)


### Bug Fixes

* **Django:** set task max retry to 1. ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([2814a53](https://github.com/openfoodfacts/open-prices/commit/2814a535dcb77825cb62f20de26b361c3185916d))

## [1.39.0](https://github.com/openfoodfacts/open-prices/compare/v1.38.0...v1.39.0) (2024-09-22)


### Features

* **prices:** new querysets to calculate min, max & average ([#452](https://github.com/openfoodfacts/open-prices/issues/452)) ([ab9ed15](https://github.com/openfoodfacts/open-prices/commit/ab9ed15b0ddc7675ed4142edf1726595ecbd5bdd))
* **prices:** new stats endpoint ([#454](https://github.com/openfoodfacts/open-prices/issues/454)) ([540feba](https://github.com/openfoodfacts/open-prices/commit/540febaf3dccdb8ade02b16f9c0ab0d28477ef89))
* **products:** new properties to calculate price min, max & average ([#453](https://github.com/openfoodfacts/open-prices/issues/453)) ([f662710](https://github.com/openfoodfacts/open-prices/commit/f6627104125e13b879f95c91169fcf7e2bd9d7b1))


### Bug Fixes

* **Django:** fix daily import script (add source in updated fields). ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([fe569d7](https://github.com/openfoodfacts/open-prices/commit/fe569d7a778da99ebe3fe81ad7b7ddf5bfdb9f09))


### Technical

* Autolabel some PRs ([#436](https://github.com/openfoodfacts/open-prices/issues/436)) ([c6122be](https://github.com/openfoodfacts/open-prices/commit/c6122be842a3b3cf2e4e6a5516381221b2e6823a))
* generate price schema ([#457](https://github.com/openfoodfacts/open-prices/issues/457)) ([4d66eee](https://github.com/openfoodfacts/open-prices/commit/4d66eee7c5b415aec2d5b81909da6193ef77a89b))
* **users:** New weekly CRON to update User counts ([#458](https://github.com/openfoodfacts/open-prices/issues/458)) ([f7072b8](https://github.com/openfoodfacts/open-prices/commit/f7072b8c9eaf549ba5d4bfebe9580306d6736977))
* **users:** update is_moderator on login ([#456](https://github.com/openfoodfacts/open-prices/issues/456)) ([67caa6f](https://github.com/openfoodfacts/open-prices/commit/67caa6f6c1d609654257613a920a11d1c3a91e4e))

## [1.38.0](https://github.com/openfoodfacts/open-prices/compare/v1.37.0...v1.38.0) (2024-09-15)


### Features

* **prices:** add API filter by labels_tags & origins_tags ([#449](https://github.com/openfoodfacts/open-prices/issues/449)) ([dab02ae](https://github.com/openfoodfacts/open-prices/commit/dab02ae2d1b402bd03d3482788958e74337a1eb3))


### Bug Fixes

* **Django:** fix babel currency list order ([#447](https://github.com/openfoodfacts/open-prices/issues/447)) ([4da6da2](https://github.com/openfoodfacts/open-prices/commit/4da6da2260dc3e7fb207738156743aafdc280606))
* **Django:** fix daily import script (avoid unique_scans_n null). ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([0656431](https://github.com/openfoodfacts/open-prices/commit/0656431c6e1ac38c31ab83944edd4631609e07b3))
* **Django:** fix daily import script (seperate bulk_create & bulk_update). ref [#376](https://github.com/openfoodfacts/open-prices/issues/376) ([294261f](https://github.com/openfoodfacts/open-prices/commit/294261fecc828c5a9032c7fb0b979b05f2403707))

## [1.37.0](https://github.com/openfoodfacts/open-prices/compare/v1.36.1...v1.37.0) (2024-09-12)


### Features

* **GDPR:** improve script to manage Picard ([#430](https://github.com/openfoodfacts/open-prices/issues/430)) ([955cecc](https://github.com/openfoodfacts/open-prices/commit/955ceccdce65b147189c9d1421d02fd0bf6577e1))
* **users:** New User.location_count field ([#440](https://github.com/openfoodfacts/open-prices/issues/440)) ([ba02e6b](https://github.com/openfoodfacts/open-prices/commit/ba02e6bfc8bf37b6e2190d24062ba8a17b704346))
* **users:** New User.product_count field ([#441](https://github.com/openfoodfacts/open-prices/issues/441)) ([c440ced](https://github.com/openfoodfacts/open-prices/commit/c440ced63d86fe3862091b30ca255f233e4b1f8c))
* **users:** New User.proof_count field ([#442](https://github.com/openfoodfacts/open-prices/issues/442)) ([2cb5fb1](https://github.com/openfoodfacts/open-prices/commit/2cb5fb123f4053261708ea177313f18c3ca43989))


### Bug Fixes

* **GDPR:** fix Picard import script after testing in prod. ref [#430](https://github.com/openfoodfacts/open-prices/issues/430) ([38e50c9](https://github.com/openfoodfacts/open-prices/commit/38e50c907f12aed3bbf54b52669adb824b5ba862))


### Technical

* **GDPR:** add proof images. ref [#213](https://github.com/openfoodfacts/open-prices/issues/213) ([db749f9](https://github.com/openfoodfacts/open-prices/commit/db749f92fc3f54cb108892e3bafe56482beed91b))

## [1.36.1](https://github.com/openfoodfacts/open-prices/compare/v1.36.0...v1.36.1) (2024-09-11)


### Technical

* **Django:** Update contributing.md. ref [#431](https://github.com/openfoodfacts/open-prices/issues/431) ([c2bfb1d](https://github.com/openfoodfacts/open-prices/commit/c2bfb1d82ad1b7464f2eb7c3ffadf0839ba28e6c))
* **Django:** Updated project setup instruction ([#432](https://github.com/openfoodfacts/open-prices/issues/432)) ([d5fa2b8](https://github.com/openfoodfacts/open-prices/commit/d5fa2b8c52c7a0e081846e2b907246421a743f67))
* fix pre-commit. ref [#425](https://github.com/openfoodfacts/open-prices/issues/425) ([211beb2](https://github.com/openfoodfacts/open-prices/commit/211beb24821a164c4446c492334cb3b8a5e5533f))
* **proofs:** simple update_location() method ([#437](https://github.com/openfoodfacts/open-prices/issues/437)) ([d54ded6](https://github.com/openfoodfacts/open-prices/commit/d54ded6feee537aba8be3a97e39f42f53d92f4a2))

## [1.36.0](https://github.com/openfoodfacts/open-prices/compare/v1.35.1...v1.36.0) (2024-09-11)


### Features

* **Django:** add model init migrations ([#413](https://github.com/openfoodfacts/open-prices/issues/413)) ([8aabad6](https://github.com/openfoodfacts/open-prices/commit/8aabad60e95bd8ca51d16b1bb78310294d60eee8))


### Technical

* add model with_stats() queryset. Add tests ([5aa00e7](https://github.com/openfoodfacts/open-prices/commit/5aa00e7d6483a0f435f69bac8ec177f4aa39038e))
* **stats:** new model update_price_count() methods ([#435](https://github.com/openfoodfacts/open-prices/issues/435)) ([b25146d](https://github.com/openfoodfacts/open-prices/commit/b25146ddca79f9bd75207131f7855b222abc3241))
* **tests:** skip Product & Location post_save signals ([#434](https://github.com/openfoodfacts/open-prices/issues/434)) ([639cee6](https://github.com/openfoodfacts/open-prices/commit/639cee6ac17836a9da9e6ded712f3529446865d9))
* Update github-projects.yml ([8d82664](https://github.com/openfoodfacts/open-prices/commit/8d826644fea2391bd9a20af973a2db3e2f164363))

## [1.35.1](https://github.com/openfoodfacts/open-prices/compare/v1.35.0...v1.35.1) (2024-09-06)


### Bug Fixes

* **Django:** improve some API returns ([#426](https://github.com/openfoodfacts/open-prices/issues/426)) ([092e436](https://github.com/openfoodfacts/open-prices/commit/092e436b58195df9fa00e2c7a9d0ab0c2c821f2f))

## [1.35.0](https://github.com/openfoodfacts/open-prices/compare/v1.34.2...v1.35.0) (2024-09-05)


### Features

* **prices:** GET /prices/id detail endpoint ([#423](https://github.com/openfoodfacts/open-prices/issues/423)) ([0d67b5c](https://github.com/openfoodfacts/open-prices/commit/0d67b5c7911876afb1f345e43f36d25675ae246b))


### Technical

* Create github-projects.yml ([092f591](https://github.com/openfoodfacts/open-prices/commit/092f591ca60302c0f9cef9188c5f812452348a54))
* fix github-project.yml ([4d9a1fd](https://github.com/openfoodfacts/open-prices/commit/4d9a1fd2d87cde22e8245822ad1d7272f951b41d))
* Update github-projects.yml ([04e9e10](https://github.com/openfoodfacts/open-prices/commit/04e9e10527bedbb0d67e210af31c71d04ab3609b))

## [1.34.2](https://github.com/openfoodfacts/open-prices/compare/v1.34.1...v1.34.2) (2024-09-04)


### Bug Fixes

* **Django:** allow querying api/status with any auth ([#417](https://github.com/openfoodfacts/open-prices/issues/417)) ([3d9b486](https://github.com/openfoodfacts/open-prices/commit/3d9b4867cab27f44cae46c2da4a788e31bfd1e13))

## [1.34.1](https://github.com/openfoodfacts/open-prices/compare/v1.34.0...v1.34.1) (2024-09-04)


### Technical

* fix static configuration ([#415](https://github.com/openfoodfacts/open-prices/issues/415)) ([79002d6](https://github.com/openfoodfacts/open-prices/commit/79002d61b7257511544b24ef8088bdaaa75aeb41))

## [1.34.0](https://github.com/openfoodfacts/open-prices/compare/v1.33.0...v1.34.0) (2024-09-02)


### Features

* rewrite backend from FastAPI to Django ([#366](https://github.com/openfoodfacts/open-prices/issues/366)) ([081a22d](https://github.com/openfoodfacts/open-prices/commit/081a22dadda4b6a388c4204bad1390759d455282))


### Bug Fixes

* **Django:** extra API fixes round 2 ([#401](https://github.com/openfoodfacts/open-prices/issues/401)) ([1bb28d8](https://github.com/openfoodfacts/open-prices/commit/1bb28d835e8f87b4c7bf622d645da633f8e54b24))
* **Django:** fix update price_counts on Price create/delete ([#404](https://github.com/openfoodfacts/open-prices/issues/404)) ([9134f3c](https://github.com/openfoodfacts/open-prices/commit/9134f3cfedc9f9715266335d582856b241de56e2))
* **Django:** run Django tests instead of FastAPI ([#402](https://github.com/openfoodfacts/open-prices/issues/402)) ([0628f62](https://github.com/openfoodfacts/open-prices/commit/0628f62ad230c9caef1f0cad16c1f4f974e7e879))
* **Django:** update CI test config. ref [#402](https://github.com/openfoodfacts/open-prices/issues/402) ([5edf691](https://github.com/openfoodfacts/open-prices/commit/5edf6914b5f26935ff82879efdfa5be9bed7dfc4))


### Technical

* add compose project name ([6c83c4c](https://github.com/openfoodfacts/open-prices/commit/6c83c4c7220a0bf2bc33972acb758797162fac75))
* always launch quality checks ([18c51f8](https://github.com/openfoodfacts/open-prices/commit/18c51f8975a42315b0623d03431f1e38f7350d5c))
* **Django:** Use select_related to avoid N+1 queries ([#403](https://github.com/openfoodfacts/open-prices/issues/403)) ([7302a0e](https://github.com/openfoodfacts/open-prices/commit/7302a0ecdaf5d1a76c3c3966951c2163ca83e3b7))
* fix CI ([#406](https://github.com/openfoodfacts/open-prices/issues/406)) ([f862116](https://github.com/openfoodfacts/open-prices/commit/f862116a64bfd4cbcfa559cf1a0546bab84d64b9))
* fix test CI ([#411](https://github.com/openfoodfacts/open-prices/issues/411)) ([982c9d1](https://github.com/openfoodfacts/open-prices/commit/982c9d100da65151cba73dd3765e4b4181998fe2))
* rename data-import folder to scripts ([612c939](https://github.com/openfoodfacts/open-prices/commit/612c939e42536318e32afb6b3419f931fc9fb460))
* **Sentry:** add Sentry environment variable (net or org). ref [#400](https://github.com/openfoodfacts/open-prices/issues/400) ([554fc3f](https://github.com/openfoodfacts/open-prices/commit/554fc3f5728202bbb13073ee2b44c07a2fcde8ab))
* try to remove image in dev.yml ([b79b052](https://github.com/openfoodfacts/open-prices/commit/b79b05224d74f2ee2f108ad5da39e4fd8886e986))
* update build branch ([682955c](https://github.com/openfoodfacts/open-prices/commit/682955c17b956933209273b3b6b9baca4032e25b))

## [1.33.0](https://github.com/openfoodfacts/open-prices/compare/v1.32.1...v1.33.0) (2024-08-22)


### Features

* **locations:** add extra filter by osm_address_city ([eb27b72](https://github.com/openfoodfacts/open-prices/commit/eb27b72d914b6e51d2249299eef0be78aba0cdc6))

## [1.32.1](https://github.com/openfoodfacts/open-prices/compare/v1.32.0...v1.32.1) (2024-08-20)


### Bug Fixes

* fix permission issue ([c6e566a](https://github.com/openfoodfacts/open-prices/commit/c6e566ad99d5229aa0a532e7535a65803365f877))

## [1.32.0](https://github.com/openfoodfacts/open-prices/compare/v1.31.1...v1.32.0) (2024-08-20)


### Features

* **products:** new filter by brands_tags ([#390](https://github.com/openfoodfacts/open-prices/issues/390)) ([a4f77c0](https://github.com/openfoodfacts/open-prices/commit/a4f77c0785acdf3ea804e198ec52e95426efe5dd))


### Technical

* add home_cache volume ([#361](https://github.com/openfoodfacts/open-prices/issues/361)) ([3ec9632](https://github.com/openfoodfacts/open-prices/commit/3ec96325dba4557eff59dfa9ba259b5ce668f5ad))
* Create label.yml ([4e9d0be](https://github.com/openfoodfacts/open-prices/commit/4e9d0bebfd0059b1347e630b2faf41eb8327650b))
* Create labeler.yml ([eae407a](https://github.com/openfoodfacts/open-prices/commit/eae407ad816d5720e2ae6548c7adf1054ef5ff4a))
* fix unit test ([#359](https://github.com/openfoodfacts/open-prices/issues/359)) ([7ca1d2f](https://github.com/openfoodfacts/open-prices/commit/7ca1d2ffc0445da2993e383af175a42fb68b7c42))

## [1.31.1](https://github.com/openfoodfacts/open-prices/compare/v1.31.0...v1.31.1) (2024-07-15)


### Technical

* move images and data dump to docker volumes ([#356](https://github.com/openfoodfacts/open-prices/issues/356)) ([dee6550](https://github.com/openfoodfacts/open-prices/commit/dee6550696b6422dd11eefaa82e6511f948e2053))

## [1.31.0](https://github.com/openfoodfacts/open-prices/compare/v1.30.0...v1.31.0) (2024-07-05)


### Features

* **prices:** new date filter by year & month ([#350](https://github.com/openfoodfacts/open-prices/issues/350)) ([65e3b2d](https://github.com/openfoodfacts/open-prices/commit/65e3b2dad806da3ee86d01b56011dd6a153861ef))

## [1.30.0](https://github.com/openfoodfacts/open-prices/compare/v1.29.1...v1.30.0) (2024-06-28)


### Features

* **locations:** add POST endpoint to create a location ([#347](https://github.com/openfoodfacts/open-prices/issues/347)) ([b05925a](https://github.com/openfoodfacts/open-prices/commit/b05925aa32229a0815b97797b5717f60430c92e9))


### Technical

* **proofs:** Use ProofCreate schema when possible. Move owner field to ProofFull ([9f09534](https://github.com/openfoodfacts/open-prices/commit/9f09534a0f17216ff9c885333ed74d21848c4443))

## [1.29.1](https://github.com/openfoodfacts/open-prices/compare/v1.29.0...v1.29.1) (2024-06-27)


### Bug Fixes

* **ci:** add some missing conventional commit types in release-please config. ref [#344](https://github.com/openfoodfacts/open-prices/issues/344) ([9117657](https://github.com/openfoodfacts/open-prices/commit/91176578342371dba1d8495801701c047ae98b5c))
* **ci:** fixed branch name for release-please. ref [#344](https://github.com/openfoodfacts/open-prices/issues/344) ([056f61e](https://github.com/openfoodfacts/open-prices/commit/056f61e786fe6e2d977b80a5edd13906f01113ca))


### Technical

* **prices:** reorganise schema inheritance to validate price updates ([#342](https://github.com/openfoodfacts/open-prices/issues/342)) ([64aac06](https://github.com/openfoodfacts/open-prices/commit/64aac0640335e4b6dfcf510a57d2ddce29aff467))
* **proofs:** reorganise schema inheritance ([#343](https://github.com/openfoodfacts/open-prices/issues/343)) ([7e17a68](https://github.com/openfoodfacts/open-prices/commit/7e17a6806e8014a4a2dfefbc5ec9c53407f336b2))
* revert release-please config to v3 ([#344](https://github.com/openfoodfacts/open-prices/issues/344)) ([739e128](https://github.com/openfoodfacts/open-prices/commit/739e12886a3a9339e9f83a7015855ae78d67563f))
* update README with links ([e985ab2](https://github.com/openfoodfacts/open-prices/commit/e985ab288cad250ca69b95ae531aceb683917972))

## [1.29.0](https://github.com/openfoodfacts/open-prices/compare/v1.28.0...v1.29.0) (2024-06-24)


### Features

* **proofs:** New location fields ([#338](https://github.com/openfoodfacts/open-prices/issues/338)) ([fe54229](https://github.com/openfoodfacts/open-prices/commit/fe54229433b2868d77413702ccdf50fd0db16ea2))
* **proofs:** New proof.currency field ([#337](https://github.com/openfoodfacts/open-prices/issues/337)) ([b9d2c90](https://github.com/openfoodfacts/open-prices/commit/b9d2c905b825e127c35b3c97e4dae1b6d054f99d))
* **proofs:** New proof.date field ([#330](https://github.com/openfoodfacts/open-prices/issues/330)) ([1b41308](https://github.com/openfoodfacts/open-prices/commit/1b41308646a5785731450a0cc86a5c208c384fc7))


### Bug Fixes

* import dumps at 3PM instead of 10AM ([#332](https://github.com/openfoodfacts/open-prices/issues/332)) ([543c54c](https://github.com/openfoodfacts/open-prices/commit/543c54c403c9ab89d559ab53dda25927998bdae3))
* **proofs:** also return proof relationships when fetching detail. ref [#338](https://github.com/openfoodfacts/open-prices/issues/338) ([d323180](https://github.com/openfoodfacts/open-prices/commit/d323180f1f0c75640b4acc8b0d3d04cc3627bfd2))
* **proofs:** improve new proof date & currency optional mgmt. ref [#327](https://github.com/openfoodfacts/open-prices/issues/327) & [#337](https://github.com/openfoodfacts/open-prices/issues/337) ([5a309b4](https://github.com/openfoodfacts/open-prices/commit/5a309b42ba03b27660ba0001e1763b24513025a4))

## [1.28.0](https://github.com/openfoodfacts/open-prices/compare/v1.27.0...v1.28.0) (2024-06-04)


### Features

* **prices:** new source field to store the app name ([#301](https://github.com/openfoodfacts/open-prices/issues/301)) ([9efd923](https://github.com/openfoodfacts/open-prices/commit/9efd92385df63af12a8b5e2a7df49e9997053a31))
* **proofs:** new source field to store the app name ([#310](https://github.com/openfoodfacts/open-prices/issues/310)) ([30ab149](https://github.com/openfoodfacts/open-prices/commit/30ab149d9af87e347145dfb76ca80e1664cdba63))

## [1.27.0](https://github.com/openfoodfacts/open-prices/compare/v1.26.0...v1.27.0) (2024-05-21)


### Features

* **location:** store OSM address country_code ([#296](https://github.com/openfoodfacts/open-prices/issues/296)) ([43485ed](https://github.com/openfoodfacts/open-prices/commit/43485ed211e0b9c022ab8f0c1adde30fc0bc6552))
* **location:** store OSM tag key & value ([#294](https://github.com/openfoodfacts/open-prices/issues/294)) ([3eeccbd](https://github.com/openfoodfacts/open-prices/commit/3eeccbde8c2676bc490721d36726d14baa903374))


### Bug Fixes

* **data:** fix daily data import script ([#299](https://github.com/openfoodfacts/open-prices/issues/299)) ([588ad52](https://github.com/openfoodfacts/open-prices/commit/588ad52e4c42735ada82121124a1782e44735a95))

## [1.26.0](https://github.com/openfoodfacts/open-prices/compare/v1.25.1...v1.26.0) (2024-05-02)


### Features

* add daily dumps of DB main tables as JSONL files ([#282](https://github.com/openfoodfacts/open-prices/issues/282)) ([9d3f1a7](https://github.com/openfoodfacts/open-prices/commit/9d3f1a7d4dc1d2a995d93910526e69dfdf218f04))


### Bug Fixes

* fix KeyError: 'unique_scans_n' error ([#273](https://github.com/openfoodfacts/open-prices/issues/273)) ([bee3b0b](https://github.com/openfoodfacts/open-prices/commit/bee3b0b7ef2af79932a4e64ec5ba9caa36a41d1d))
* fix the user agent ([#276](https://github.com/openfoodfacts/open-prices/issues/276)) ([f7b0945](https://github.com/openfoodfacts/open-prices/commit/f7b094563d9e522475d2c8a5f5588e089d7a5f18))

## [1.25.1](https://github.com/openfoodfacts/open-prices/compare/v1.25.0...v1.25.1) (2024-04-17)


### Bug Fixes

* **proof:** remove is_public flag ([#267](https://github.com/openfoodfacts/open-prices/issues/267)) ([0e300c8](https://github.com/openfoodfacts/open-prices/commit/0e300c8b02799fde7e2e56eb2c7c50a6a5184d89))
* remove proof.is_public field in DB ([#270](https://github.com/openfoodfacts/open-prices/issues/270)) ([8049502](https://github.com/openfoodfacts/open-prices/commit/804950282770098555381674a4503d0e17f46009))

## [1.25.0](https://github.com/openfoodfacts/open-prices/compare/v1.24.1...v1.25.0) (2024-04-03)


### Features

* sync ALL products (obf, opff, opf) ([#264](https://github.com/openfoodfacts/open-prices/issues/264)) ([9f876c4](https://github.com/openfoodfacts/open-prices/commit/9f876c4e6c5ee7e8221273065d3f2c18163b8c34))


### Bug Fixes

* start a new db session before each flavor import. ref [#264](https://github.com/openfoodfacts/open-prices/issues/264) ([814078b](https://github.com/openfoodfacts/open-prices/commit/814078b662e629ae9861e3f10bd8375024d93f94))

## [1.24.1](https://github.com/openfoodfacts/open-prices/compare/v1.24.0...v1.24.1) (2024-03-27)


### Bug Fixes

* fix set_cookie call ([00d311f](https://github.com/openfoodfacts/open-prices/commit/00d311fa4a59a6e3810b51a0c45fc403ce4d285c))
* setting cookie on the response ([#242](https://github.com/openfoodfacts/open-prices/issues/242)) ([2969abe](https://github.com/openfoodfacts/open-prices/commit/2969abe25b765bc1c38e78d64d6d879089b2a290))

## [1.24.0](https://github.com/openfoodfacts/open-prices/compare/v1.23.0...v1.24.0) (2024-03-18)


### Features

* new Product.ecoscore_grade field ([#247](https://github.com/openfoodfacts/open-prices/issues/247)) ([fa89ef8](https://github.com/openfoodfacts/open-prices/commit/fa89ef8b988e1796697539d3fc72292b0021b74a))
* new Product.nova_group field ([#251](https://github.com/openfoodfacts/open-prices/issues/251)) ([e611b11](https://github.com/openfoodfacts/open-prices/commit/e611b1116be30ddda2d029ee2770b62bedc1ab0e))
* **prices:** allow moderators to delete prices ([#260](https://github.com/openfoodfacts/open-prices/issues/260)) ([0c3d232](https://github.com/openfoodfacts/open-prices/commit/0c3d2328a81b2e8c0bb04bf60039e56719ae8ceb))
* **prices:** allow moderators to edit prices ([#259](https://github.com/openfoodfacts/open-prices/issues/259)) ([dcb463b](https://github.com/openfoodfacts/open-prices/commit/dcb463b95dae8916781ee7c952a3b246f848fe59))
* **product:** new source_last_synced field ([#256](https://github.com/openfoodfacts/open-prices/issues/256)) ([e6be855](https://github.com/openfoodfacts/open-prices/commit/e6be855e822f8c0e304293e2a8b68fd6dfaa5ed4))


### Bug Fixes

* **products:** fix filter by labels_tags ([#252](https://github.com/openfoodfacts/open-prices/issues/252)) ([ac68218](https://github.com/openfoodfacts/open-prices/commit/ac682184085ea0781b1a0bf634fc9a79c105316e))
* **products:** update products added first in Open Prices ([#250](https://github.com/openfoodfacts/open-prices/issues/250)) ([bef2932](https://github.com/openfoodfacts/open-prices/commit/bef29325ba7ac5c6d7e113174a290a988fc82d5c))
* **sync:** tentative fix of Product sync with OFF ([#257](https://github.com/openfoodfacts/open-prices/issues/257)) ([68f0b6c](https://github.com/openfoodfacts/open-prices/commit/68f0b6c729aba9f9c76ae140aa226d5f358f63f4))
* **tests:** use ProductFull for fixtures ([#253](https://github.com/openfoodfacts/open-prices/issues/253)) ([2d7b83c](https://github.com/openfoodfacts/open-prices/commit/2d7b83c2e3b149a58f51dd7614e8728f9db3b997))


### Technical

* improve examples of Price schema ([#248](https://github.com/openfoodfacts/open-prices/issues/248)) ([2527942](https://github.com/openfoodfacts/open-prices/commit/25279427a482f7a5b1135c939e6a4033eca00b65))
* Improve typing, pre-commit, updates openfoodfacts package ([#198](https://github.com/openfoodfacts/open-prices/issues/198)) ([ff03b0c](https://github.com/openfoodfacts/open-prices/commit/ff03b0cbbe4e43994fb6e924b19f1dd343e19444))

## [1.23.0](https://github.com/openfoodfacts/open-prices/compare/v1.22.0...v1.23.0) (2024-03-05)


### Features

* add PATCH endpoint to update proof ([#235](https://github.com/openfoodfacts/open-prices/issues/235)) ([6d05821](https://github.com/openfoodfacts/open-prices/commit/6d0582124c8d885416144e367e7d5495921c902e))
* new Product.nutriscore_grade field ([#239](https://github.com/openfoodfacts/open-prices/issues/239)) ([2724893](https://github.com/openfoodfacts/open-prices/commit/272489399bd5f5a565a732a8e03145a9a69116c1))
* **products:** new filter by categories_tags ([#234](https://github.com/openfoodfacts/open-prices/issues/234)) ([3676381](https://github.com/openfoodfacts/open-prices/commit/3676381be957e990d1328a1b373a5b4f58fc4bbb))
* **products:** new filter by labels_tags ([#238](https://github.com/openfoodfacts/open-prices/issues/238)) ([09fb20d](https://github.com/openfoodfacts/open-prices/commit/09fb20dd17e5779a4d14ea88965da93b4e37c710))


### Bug Fixes

* **prices:** improve private proof filtering depending on user ([#241](https://github.com/openfoodfacts/open-prices/issues/241)) ([a3503b0](https://github.com/openfoodfacts/open-prices/commit/a3503b0a3c912be1f88ecdf0c81b2da797754c46))
* remove trailing slash in API endpoints ([#233](https://github.com/openfoodfacts/open-prices/issues/233)) ([31a840d](https://github.com/openfoodfacts/open-prices/commit/31a840d08e27d581d91f7eb18d9599a6a5c69741))
* **tests:** use LocationFull for fixtures ([#240](https://github.com/openfoodfacts/open-prices/issues/240)) ([f04a53f](https://github.com/openfoodfacts/open-prices/commit/f04a53f6132905ff2f5c16b7bd9854992092885e))


### Technical

* fix restart policy for nginx ([#232](https://github.com/openfoodfacts/open-prices/issues/232)) ([e924d00](https://github.com/openfoodfacts/open-prices/commit/e924d0021fb97b5126b80fab859a486c5d273e49))
* Simplify api.py (move endpoints to their own routers) ([#226](https://github.com/openfoodfacts/open-prices/issues/226)) ([683600b](https://github.com/openfoodfacts/open-prices/commit/683600b320b0f2dc5908c1cdc2293d5a8009e94a))

## [1.22.0](https://github.com/openfoodfacts/open-prices/compare/v1.21.0...v1.22.0) (2024-02-24)


### Features

* add endpoint to update price ([#202](https://github.com/openfoodfacts/open-prices/issues/202)) ([a4b66a6](https://github.com/openfoodfacts/open-prices/commit/a4b66a673771835533bd615e0495e495552c97da))
* allow filtering Prices by proof_id([#219](https://github.com/openfoodfacts/open-prices/issues/219)) ([a26d1b2](https://github.com/openfoodfacts/open-prices/commit/a26d1b22b445d7baadc7020baf560f966c394d91))
* new GET proof by id endpoint ([#228](https://github.com/openfoodfacts/open-prices/issues/228)) ([177a8d2](https://github.com/openfoodfacts/open-prices/commit/177a8d2ebf11450739dfb94c8abd7d73df93d573))
* translate landing page in spanish ([#230](https://github.com/openfoodfacts/open-prices/issues/230)) ([ef019fc](https://github.com/openfoodfacts/open-prices/commit/ef019fc45de7cc39b3c31d4c92c0d2fbca51f80a))


### Bug Fixes

* fix price update endpoint ([#227](https://github.com/openfoodfacts/open-prices/issues/227)) ([5ec2e2e](https://github.com/openfoodfacts/open-prices/commit/5ec2e2e6bfe3ef8fc87f561942b1f2150c8c3e4e))

## [1.21.0](https://github.com/openfoodfacts/open-prices/compare/v1.20.0...v1.21.0) (2024-02-21)


### Features

* add a route to get all user proofs ([c4b6a7a](https://github.com/openfoodfacts/open-prices/commit/c4b6a7aa4661bb4bc2e632aa9f6aa3ed321a8363))
* add advanced filtering on GET /prices ([#29](https://github.com/openfoodfacts/open-prices/issues/29)) ([9b52406](https://github.com/openfoodfacts/open-prices/commit/9b52406167b8338499274157dbe2690fc962af27))
* add an endpoint to delete a session ([#174](https://github.com/openfoodfacts/open-prices/issues/174)) ([a2955dc](https://github.com/openfoodfacts/open-prices/commit/a2955dc130c4edaa05177682a16c61a075615110))
* add CORS configuration ([#62](https://github.com/openfoodfacts/open-prices/issues/62)) ([79de31b](https://github.com/openfoodfacts/open-prices/commit/79de31bb867c1ea945adf8bab6f12d841012d207))
* add endpoint to retrieve location by osm data ([#108](https://github.com/openfoodfacts/open-prices/issues/108)) ([b317014](https://github.com/openfoodfacts/open-prices/commit/b3170148fb4585448de82336fcb871c315228130))
* add endpoint to retrieve product by code ([#106](https://github.com/openfoodfacts/open-prices/issues/106)) ([70f4567](https://github.com/openfoodfacts/open-prices/commit/70f4567bf5a97d7014064bae2b0454e04cd6f7e1))
* add extra filters on GET /prices ([#100](https://github.com/openfoodfacts/open-prices/issues/100)) ([27edae3](https://github.com/openfoodfacts/open-prices/commit/27edae3db6fb00b352192b3e9cdb30f05d6c87e2))
* add filter on Proof.price_count field ([#187](https://github.com/openfoodfacts/open-prices/issues/187)) ([0068cd5](https://github.com/openfoodfacts/open-prices/commit/0068cd56c4b585e95d02f885911de5bd88556c31))
* add labels_tags field ([ea2bdb0](https://github.com/openfoodfacts/open-prices/commit/ea2bdb07e66a6c302a929a6f1ca348f3f5bf5a54))
* add location filter on price_count ([#142](https://github.com/openfoodfacts/open-prices/issues/142)) ([1237687](https://github.com/openfoodfacts/open-prices/commit/12376873395eedebcd9f0246c9a7cb5ebffa9ff7))
* add location.price_count to keep track of number of prices ([#140](https://github.com/openfoodfacts/open-prices/issues/140)) ([817663f](https://github.com/openfoodfacts/open-prices/commit/817663f4d2564fb3e0b3e0ba913652ac934a7b74))
* add openapi tags on endpoints ([#88](https://github.com/openfoodfacts/open-prices/issues/88)) ([e7b0c14](https://github.com/openfoodfacts/open-prices/commit/e7b0c14f88e8ae11279ffe7abed06172fda1998b))
* add pagination on GET /prices ([#28](https://github.com/openfoodfacts/open-prices/issues/28)) ([4e39b71](https://github.com/openfoodfacts/open-prices/commit/4e39b712e12a6a3877c71acde768809c69b2c138))
* add price filters on category_tag, labels_tags & origins_tags ([#113](https://github.com/openfoodfacts/open-prices/issues/113)) ([2a1e350](https://github.com/openfoodfacts/open-prices/commit/2a1e350e7ecc5bb6b3aaa0d9042f96a6153c219e))
* add price.origins_tags field ([#110](https://github.com/openfoodfacts/open-prices/issues/110)) ([46e0c7f](https://github.com/openfoodfacts/open-prices/commit/46e0c7fc8de9bf66dd401786cfd83fc7468f6584))
* add price.price_is_discounted field ([#163](https://github.com/openfoodfacts/open-prices/issues/163)) ([a73e460](https://github.com/openfoodfacts/open-prices/commit/a73e4606846e08261a9cc00d1d56fa82c5d23382))
* add price.price_per field ([#127](https://github.com/openfoodfacts/open-prices/issues/127)) ([5740271](https://github.com/openfoodfacts/open-prices/commit/57402714cb0eee7962d48d340da07e76115ffe33))
* add price.price_without_discount field ([#130](https://github.com/openfoodfacts/open-prices/issues/130)) ([5e3be73](https://github.com/openfoodfacts/open-prices/commit/5e3be7309572bd2082023f5775f16c34875bfedc))
* add Price.product_name field ([#83](https://github.com/openfoodfacts/open-prices/issues/83)) ([36d551f](https://github.com/openfoodfacts/open-prices/commit/36d551f441c2cbe83c76680a0f69e98c34a963c4))
* add product filter on price_count ([#134](https://github.com/openfoodfacts/open-prices/issues/134)) ([3f687d2](https://github.com/openfoodfacts/open-prices/commit/3f687d257f8470a74fadf439731cd8c7201d8ae9))
* add product.price_count field to keep track of number of prices ([#129](https://github.com/openfoodfacts/open-prices/issues/129)) ([73b32e6](https://github.com/openfoodfacts/open-prices/commit/73b32e69377075e24d4768503c1530c483f9115e))
* add proof object in price response ([#131](https://github.com/openfoodfacts/open-prices/issues/131)) ([450b82e](https://github.com/openfoodfacts/open-prices/commit/450b82eb7d4da22d06eda4e9a29662a42e3a1a47))
* add proof support ([19ee604](https://github.com/openfoodfacts/open-prices/commit/19ee604e702ae5ce5d5a05d6380a82ade547910c))
* add proof.is_public field ([#126](https://github.com/openfoodfacts/open-prices/issues/126)) ([20a4b16](https://github.com/openfoodfacts/open-prices/commit/20a4b16651467c82c134f5e5532e3b44a23802b0))
* add proof.price_count to keep track of number of prices ([#185](https://github.com/openfoodfacts/open-prices/issues/185)) ([1637f36](https://github.com/openfoodfacts/open-prices/commit/1637f362a0353801c3813da29709f3c202fea31c))
* add Proof.type field ([#68](https://github.com/openfoodfacts/open-prices/issues/68)) ([d211c0a](https://github.com/openfoodfacts/open-prices/commit/d211c0a8b920bc8dc1b9e19c6af0995fed9c15eb))
* add relationship objects in response of GET /prices ([#92](https://github.com/openfoodfacts/open-prices/issues/92)) ([2156690](https://github.com/openfoodfacts/open-prices/commit/21566904373fde48a4b5f5a7af11450bf2606896))
* add sorting on GET /prices ([#90](https://github.com/openfoodfacts/open-prices/issues/90)) ([7139ec9](https://github.com/openfoodfacts/open-prices/commit/7139ec950fd44d42d9d6e3a6816c579ca91a4dde))
* add support for cookie authentication ([9e8413d](https://github.com/openfoodfacts/open-prices/commit/9e8413d83ed1916cf170a0d1c286a4990adcd540))
* add user sessions ([#149](https://github.com/openfoodfacts/open-prices/issues/149)) ([a23977e](https://github.com/openfoodfacts/open-prices/commit/a23977e2b1943ecda64fccb22f3b399121c5ab89)), closes [#148](https://github.com/openfoodfacts/open-prices/issues/148)
* add user.price_count to keep track of number of prices ([#143](https://github.com/openfoodfacts/open-prices/issues/143)) ([0f13566](https://github.com/openfoodfacts/open-prices/commit/0f135668cc949c5d19d4fa0bbb6d5bb396576428))
* add vue.js frontend on /app ([ca38cbf](https://github.com/openfoodfacts/open-prices/commit/ca38cbf0fd5222be59c53e650ea114d249c72834))
* additional tests on Price create ([#60](https://github.com/openfoodfacts/open-prices/issues/60)) ([bcbcc2a](https://github.com/openfoodfacts/open-prices/commit/bcbcc2aa96767e5ce5abbcb1155f4b5208236e71))
* allow to upload price of barcode-less products ([#53](https://github.com/openfoodfacts/open-prices/issues/53)) ([d44d86d](https://github.com/openfoodfacts/open-prices/commit/d44d86df2829b62db5441904a0644f062923cde3))
* ask for proof type when creating ([#95](https://github.com/openfoodfacts/open-prices/issues/95)) ([529cdce](https://github.com/openfoodfacts/open-prices/commit/529cdcebb75d95f8f1e3e5596da36cdc51c8b444))
* **auth:** avoid recreating existing user on login ([#144](https://github.com/openfoodfacts/open-prices/issues/144)) ([502539c](https://github.com/openfoodfacts/open-prices/commit/502539cfbbc06a70912ee153744658526f4dd6a4))
* authentication workflow and store user token ([#22](https://github.com/openfoodfacts/open-prices/issues/22)) ([81bab91](https://github.com/openfoodfacts/open-prices/commit/81bab912dca1b0c0c9305a794a19e8f23bd9148d))
* fetch location data from OpenStreetMap Nominatim ([#38](https://github.com/openfoodfacts/open-prices/issues/38)) ([2044e6b](https://github.com/openfoodfacts/open-prices/commit/2044e6bdc287e361e891505dca55df8ce9140082))
* fetch product data from OpenFoodFacts ([#49](https://github.com/openfoodfacts/open-prices/issues/49)) ([cc5a778](https://github.com/openfoodfacts/open-prices/commit/cc5a778d11bb0596582c488614b45c176ea7b123))
* GET /locations/id endpoint to get location details ([#37](https://github.com/openfoodfacts/open-prices/issues/37)) ([4a4eca1](https://github.com/openfoodfacts/open-prices/commit/4a4eca1c1a8fc4e618d189f66a6e2bea5467c6d4))
* GET /products/id endpoint to get product details ([#46](https://github.com/openfoodfacts/open-prices/issues/46)) ([74f011c](https://github.com/openfoodfacts/open-prices/commit/74f011ce1d112445f18a132de060edf612683e53))
* import product DB every day ([#119](https://github.com/openfoodfacts/open-prices/issues/119)) ([b60c3ac](https://github.com/openfoodfacts/open-prices/commit/b60c3ac867d972f31a2c8dd731246d21437e2ecc))
* import script for GDPR requests csv (Auchan, Carrefour, E.Leclerc, Intermarché) ([#209](https://github.com/openfoodfacts/open-prices/issues/209)) ([0c491e4](https://github.com/openfoodfacts/open-prices/commit/0c491e4c5d19f06dedd112db46f7ff2e3c10a8ce))
* locations GET endpoint ([#138](https://github.com/openfoodfacts/open-prices/issues/138)) ([300697f](https://github.com/openfoodfacts/open-prices/commit/300697f0f7c12ae308a5e0a04cd5515afdda720f))
* manage webp proof uploads ([#98](https://github.com/openfoodfacts/open-prices/issues/98)) ([830315b](https://github.com/openfoodfacts/open-prices/commit/830315bff181761eb9c015d931471f81db9a429b))
* new DELETE prices endpoint ([#179](https://github.com/openfoodfacts/open-prices/issues/179)) ([35d9f6e](https://github.com/openfoodfacts/open-prices/commit/35d9f6e96e65102af34382d03670f5e6bb55a761))
* new DELETE proofs endpoint ([#197](https://github.com/openfoodfacts/open-prices/issues/197)) ([6066982](https://github.com/openfoodfacts/open-prices/commit/6066982a0d31458fe65ab23b8c503e86280a424c))
* new Product.brands field ([#93](https://github.com/openfoodfacts/open-prices/issues/93)) ([fd359dc](https://github.com/openfoodfacts/open-prices/commit/fd359dc3b6635455e21c1df8393559d0a7c62224))
* new Product.brands_tags array field ([#207](https://github.com/openfoodfacts/open-prices/issues/207)) ([ba5b917](https://github.com/openfoodfacts/open-prices/commit/ba5b91711fe5585a46588219d68c763cf49ef57e))
* new Product.categories_tags array field ([#192](https://github.com/openfoodfacts/open-prices/issues/192)) ([e9d73ae](https://github.com/openfoodfacts/open-prices/commit/e9d73ae194629f52509a3098e88858536530e1d2))
* new Product.labels_tags array field ([#208](https://github.com/openfoodfacts/open-prices/issues/208)) ([95aa5fb](https://github.com/openfoodfacts/open-prices/commit/95aa5fb467011c2f566b7315b715c212de665056))
* new Product.product_quantity_unit field ([#194](https://github.com/openfoodfacts/open-prices/issues/194)) ([aa353bf](https://github.com/openfoodfacts/open-prices/commit/aa353bfa4a9730fd0fef1092e92fe5f070761bf5))
* new user.is_moderator field ([#183](https://github.com/openfoodfacts/open-prices/issues/183)) ([450305b](https://github.com/openfoodfacts/open-prices/commit/450305ba7c0868b2649a1b66e2867efa9632b1a1))
* on Price create, create (or get) Location, and link them ([#36](https://github.com/openfoodfacts/open-prices/issues/36)) ([003de11](https://github.com/openfoodfacts/open-prices/commit/003de11bb2ffc30e0e4af5631b1aa1fabc24a763))
* on Price create, create (or get) Product, and link them ([#45](https://github.com/openfoodfacts/open-prices/issues/45)) ([71cf40a](https://github.com/openfoodfacts/open-prices/commit/71cf40ac914599d7884f848ae09dde02402cf1c7))
* paginate, filter & order proofs ([#150](https://github.com/openfoodfacts/open-prices/issues/150)) ([ed53599](https://github.com/openfoodfacts/open-prices/commit/ed535992b4dc5228a82efe4163125dc45a942b18))
* Price model ([#23](https://github.com/openfoodfacts/open-prices/issues/23)) ([56a853b](https://github.com/openfoodfacts/open-prices/commit/56a853bc6c5da2271821e9b6d8ecaab661a9d232))
* price POST endpoint ([#24](https://github.com/openfoodfacts/open-prices/issues/24)) ([0bf98ca](https://github.com/openfoodfacts/open-prices/commit/0bf98cab7da5cae0554458b4bc7d03b8af896aff))
* **price:** add filter on created field ([689d4ab](https://github.com/openfoodfacts/open-prices/commit/689d4abc32ac487863985a896f58d36149dcc3f0))
* prices GET endpoint ([#26](https://github.com/openfoodfacts/open-prices/issues/26)) ([a769910](https://github.com/openfoodfacts/open-prices/commit/a769910b6aaded9c7f6c52942fdf93ba17a6e72c))
* products GET endpoint ([#122](https://github.com/openfoodfacts/open-prices/issues/122)) ([f80d80b](https://github.com/openfoodfacts/open-prices/commit/f80d80bf6370f80da5fe4eaa6551a92b01459e88))
* return Price.owner info ([6e922f3](https://github.com/openfoodfacts/open-prices/commit/6e922f30029a9f9558ff070d3dc7c4330dd7e08f))
* simple Location model ([#35](https://github.com/openfoodfacts/open-prices/issues/35)) ([32562ad](https://github.com/openfoodfacts/open-prices/commit/32562adcf52544a0ac388bdefa7df0cccdc3fb67))
* simple Product model ([#44](https://github.com/openfoodfacts/open-prices/issues/44)) ([2bfa8f6](https://github.com/openfoodfacts/open-prices/commit/2bfa8f682148b97299be2c7e483e16e93d743d0c))
* simply Price.currency validation ([#67](https://github.com/openfoodfacts/open-prices/issues/67)) ([d7dfb0c](https://github.com/openfoodfacts/open-prices/commit/d7dfb0cbb3d8e8efeb2f5e6b92cffb5296ab9863))
* User model ([#21](https://github.com/openfoodfacts/open-prices/issues/21)) ([556cc6f](https://github.com/openfoodfacts/open-prices/commit/556cc6f65ab25474c9be9ecd505ca99841906832))
* users GET endpoint ([#147](https://github.com/openfoodfacts/open-prices/issues/147)) ([6fdb640](https://github.com/openfoodfacts/open-prices/commit/6fdb640ade463d35356f8c6dfde56808520ebe00))


### Bug Fixes

* add --batch-size param to CLI command ([dca9098](https://github.com/openfoodfacts/open-prices/commit/dca9098e949c538e811ecb34a3439ad79137212c))
* add /api/v1 prefix to all relevant routes ([#74](https://github.com/openfoodfacts/open-prices/issues/74)) ([353e59f](https://github.com/openfoodfacts/open-prices/commit/353e59fb772c3067a1db5db4ecd8d6ad3fe49e60))
* add image serving ([5808b7a](https://github.com/openfoodfacts/open-prices/commit/5808b7a1effad8ccccdf88681f5a31aa2c77a891))
* add index on products.price_count field ([9fdfdcd](https://github.com/openfoodfacts/open-prices/commit/9fdfdcd14fc8322697f6d35a27846c310d552122))
* add missing filter on Product.product_id field. ref [#134](https://github.com/openfoodfacts/open-prices/issues/134) ([0ab9f9d](https://github.com/openfoodfacts/open-prices/commit/0ab9f9d286e83c926ece1e8719ab2323a88b1596))
* add prod env config ([8ced9d1](https://github.com/openfoodfacts/open-prices/commit/8ced9d17b1e7c2d56880cdff743fe81bf6c214b6))
* add status endpoint ([b3ddad9](https://github.com/openfoodfacts/open-prices/commit/b3ddad955d80b18b47e8a6fc855692eba16b1f55))
* always return proof.file_path for proof uploaded by the user ([#132](https://github.com/openfoodfacts/open-prices/issues/132)) ([fe14346](https://github.com/openfoodfacts/open-prices/commit/fe14346286fd5b645d610598bc3f70e5d8e8d831))
* better fetch location city from OSM. ref [#38](https://github.com/openfoodfacts/open-prices/issues/38) ([c37e7a6](https://github.com/openfoodfacts/open-prices/commit/c37e7a6e85b4999622cd503d7f65481f69050540))
* bump release please version ([a37e7da](https://github.com/openfoodfacts/open-prices/commit/a37e7daf66548b3c168491d7c68585ed4753c90e))
* CORS: revert configuration. add openfoodfacts-explorer to whitelist ([e3e9098](https://github.com/openfoodfacts/open-prices/commit/e3e9098a766785833500f4bcd0db545f4a374bbd))
* CORS: temporarily allow all origins in deployed envs. ref [#65](https://github.com/openfoodfacts/open-prices/issues/65) ([06f2560](https://github.com/openfoodfacts/open-prices/commit/06f2560906f64ceb5add4d850cb15ec15a98b425))
* fix AttributeError in fetch_product_openfoodfacts_details ([#161](https://github.com/openfoodfacts/open-prices/issues/161)) ([ffd9d65](https://github.com/openfoodfacts/open-prices/commit/ffd9d65bef7e744bdf6e3171e5cc6a3315287035))
* fix container deploy config ([36c4f1b](https://github.com/openfoodfacts/open-prices/commit/36c4f1b060045a98d9a00065664d945d3cd7e5b1))
* fix db error ([#125](https://github.com/openfoodfacts/open-prices/issues/125)) ([57e4adb](https://github.com/openfoodfacts/open-prices/commit/57e4adb41bf29ef94fc5542e3179141f28727c09))
* fix duplicate key error due to duplicate products ([bd6ff9c](https://github.com/openfoodfacts/open-prices/commit/bd6ff9c8b2d531a83469c232988a6c0352583887))
* fix email sign-in ([#170](https://github.com/openfoodfacts/open-prices/issues/170)) ([69d65c0](https://github.com/openfoodfacts/open-prices/commit/69d65c0278092bd43f461caa1913c891fee5174b))
* fix github config ([7edfa8d](https://github.com/openfoodfacts/open-prices/commit/7edfa8dd9b777c50be2f4f78aa43ef87dd7c93e2))
* fix labels_tags field validator ([#69](https://github.com/openfoodfacts/open-prices/issues/69)) ([5f23977](https://github.com/openfoodfacts/open-prices/commit/5f23977116d846acf288a031f70da0adac5ce34f))
* fix landing page ([cf9bb9d](https://github.com/openfoodfacts/open-prices/commit/cf9bb9d44c324e7b7a016be9ff2e1fdc23795917))
* fix locations GET filters. ref [#138](https://github.com/openfoodfacts/open-prices/issues/138) ([3d75e16](https://github.com/openfoodfacts/open-prices/commit/3d75e165d76b74e1ca352c080533d11cc66e0699))
* fix migration parent id. ref [#183](https://github.com/openfoodfacts/open-prices/issues/183) ([c62c52a](https://github.com/openfoodfacts/open-prices/commit/c62c52a33d1dde92e1e16f676afd9b79e27a365d))
* fix parsing bug in import_product_db ([#164](https://github.com/openfoodfacts/open-prices/issues/164)) ([40f2c2a](https://github.com/openfoodfacts/open-prices/commit/40f2c2afd094eef225ac8af3a1d89bd34d970e25))
* fix product_quantity DB error ([8196bc2](https://github.com/openfoodfacts/open-prices/commit/8196bc238b645d3f22d50e87bf3ba3d038fa7f85))
* fix product.unique_scans_n server_default ([54202d0](https://github.com/openfoodfacts/open-prices/commit/54202d002aad78f0ab3adf036f8eb8b1f7f27403))
* fix ProofCreate schema ([ed34567](https://github.com/openfoodfacts/open-prices/commit/ed345675a414a6f6aea43036de52a914239f9fc6))
* fix release please ([#78](https://github.com/openfoodfacts/open-prices/issues/78)) ([86bb591](https://github.com/openfoodfacts/open-prices/commit/86bb5911758c359d6e2218ac836191f58b91fc4f))
* fix some typos in the landing page ([#51](https://github.com/openfoodfacts/open-prices/issues/51)) ([e5fee84](https://github.com/openfoodfacts/open-prices/commit/e5fee84246304e375c3fa0421e08cdd53ba07ad1))
* fix tests following addition of Price.id field in schema. ref [#179](https://github.com/openfoodfacts/open-prices/issues/179) ([2818540](https://github.com/openfoodfacts/open-prices/commit/2818540040943bf56741909c8dbc7511564bcea5))
* fix unique_scans_n null values ([b967d5a](https://github.com/openfoodfacts/open-prices/commit/b967d5a4eb3a09f93aab4562f7c052d8db7f684a))
* improve landing page ([#71](https://github.com/openfoodfacts/open-prices/issues/71)) ([ec79ccc](https://github.com/openfoodfacts/open-prices/commit/ec79ccc3ff1eac44e65b98ed2e3561227648e674))
* improve price fetch performance ([#118](https://github.com/openfoodfacts/open-prices/issues/118)) ([1b65ea2](https://github.com/openfoodfacts/open-prices/commit/1b65ea22e31fdf38bcbadb58314e200ff095964c))
* lint last alembic version ([1b0667d](https://github.com/openfoodfacts/open-prices/commit/1b0667d09b19c4dc531c74eabdec85ec44caa23c))
* lowercase the user_id ([#215](https://github.com/openfoodfacts/open-prices/issues/215)) ([21444ff](https://github.com/openfoodfacts/open-prices/commit/21444ffeb86c9b3feaa9468ffcbb28e0421f7663))
* normalize all tags values ([9402bbb](https://github.com/openfoodfacts/open-prices/commit/9402bbb7dcbcfa44c65ce45639865ec91bd2e172))
* Product.brands should be a string. ref [#93](https://github.com/openfoodfacts/open-prices/issues/93) ([7bbf1fc](https://github.com/openfoodfacts/open-prices/commit/7bbf1fcdf470bf74546ac740870694017b1a35a1))
* return 201 instead of 200 on price (& proof) create ([#66](https://github.com/openfoodfacts/open-prices/issues/66)) ([af543cf](https://github.com/openfoodfacts/open-prices/commit/af543cf924f7502000d13b369717d7c22967d980))
* stop using global db, use get_db instead ([#30](https://github.com/openfoodfacts/open-prices/issues/30)) ([9739734](https://github.com/openfoodfacts/open-prices/commit/97397344b1e7ef7af17bc7a86445a651815a4f29))
* strip user_id ([66a9c04](https://github.com/openfoodfacts/open-prices/commit/66a9c046b4090fd9cc8db3dd923d6cb199925239))
* transform async func into func ([22a5f0d](https://github.com/openfoodfacts/open-prices/commit/22a5f0d32c44151b6816987c87829877d54ab798))
* update docker-compose.yml to add postgres service ([0b5c8af](https://github.com/openfoodfacts/open-prices/commit/0b5c8af7f713fd4a48a6bf56e011aa57dd1be588))
* update pre-commit config ([5cc63f4](https://github.com/openfoodfacts/open-prices/commit/5cc63f4116aa85c42f22aeae7a7531d946efb950))
* use black + isort on all files ([877f3c6](https://github.com/openfoodfacts/open-prices/commit/877f3c6a4a57553ae9604722b81ddacd426d722a))
* use opsession instead of session as cookie name ([#177](https://github.com/openfoodfacts/open-prices/issues/177)) ([dfd3e6a](https://github.com/openfoodfacts/open-prices/commit/dfd3e6ad18960b4560fdceb74171651256219fd4))
* use time.sleep instead of asyncio.sleep in non-corountine function ([1ccffd6](https://github.com/openfoodfacts/open-prices/commit/1ccffd6f5dfb22342bea65f63cb2cde39d5ac352))


### Technical

* add a link to the frontend repo ([#111](https://github.com/openfoodfacts/open-prices/issues/111)) ([cd2f34b](https://github.com/openfoodfacts/open-prices/commit/cd2f34b90d454ae708e08fb5994b0cecb256e728))
* add fr landing page ([#155](https://github.com/openfoodfacts/open-prices/issues/155)) ([c163bfd](https://github.com/openfoodfacts/open-prices/commit/c163bfda88c6dd842ce0938bae43c3de69ec3a3e))
* add gh_pages documentation ([6f8bf6e](https://github.com/openfoodfacts/open-prices/commit/6f8bf6e9de54ce5d9795871499d8c8190966d718))
* add github workflow to generate doc ([afb8344](https://github.com/openfoodfacts/open-prices/commit/afb83441d2f62e3f7294fb20c8e451989dc769f5))
* add migration files to docker image ([895fe93](https://github.com/openfoodfacts/open-prices/commit/895fe9329064b84067199d320492accaf3e29379))
* add poetry config instead of requirements.txt ([8791d8a](https://github.com/openfoodfacts/open-prices/commit/8791d8a5f213d6c7f27230a0a64b2acc1d6a1be9))
* add tutorial + improve main doc page ([#116](https://github.com/openfoodfacts/open-prices/issues/116)) ([a01a5a0](https://github.com/openfoodfacts/open-prices/commit/a01a5a0b043954fb0f5b7c7d078cfed5c91e55fb))
* add tutorial for multiple products (shop shelf) ([#176](https://github.com/openfoodfacts/open-prices/issues/176)) ([ab33fc2](https://github.com/openfoodfacts/open-prices/commit/ab33fc21b13fa1403d8720640749918fa2fec2ff))
* add typing information ([cc5e383](https://github.com/openfoodfacts/open-prices/commit/cc5e383c88bfb9fd69a309230ad691f3b1ac5757))
* allow deployment in prod ([e174992](https://github.com/openfoodfacts/open-prices/commit/e1749928b807c386842ab6634302bc90b7f28c75))
* fix container deploy ([87e245c](https://github.com/openfoodfacts/open-prices/commit/87e245c5f907978245294639f10b0db83e83a5ce))
* fix CORS config ([d4e363a](https://github.com/openfoodfacts/open-prices/commit/d4e363a1ccc24d883187cb370df1d15f7327a87b))
* fix deployment ([0722ee3](https://github.com/openfoodfacts/open-prices/commit/0722ee34c0dbe1639d955a14d59446f8dc7b39fd))
* fix deployment ([7c5e460](https://github.com/openfoodfacts/open-prices/commit/7c5e4607609493c88e7285ad4acc9b786aab476a))
* improve landing page ([#109](https://github.com/openfoodfacts/open-prices/issues/109)) ([ee2cbd8](https://github.com/openfoodfacts/open-prices/commit/ee2cbd869f25157204d942db3ce2c3e17b4439b5))
* improve setup documentation ([#15](https://github.com/openfoodfacts/open-prices/issues/15)) ([fa662c4](https://github.com/openfoodfacts/open-prices/commit/fa662c4346d4604f495a8520455d60f0c6b572f2))
* **main:** release 1.0.0 ([ef1c578](https://github.com/openfoodfacts/open-prices/commit/ef1c578206702f254e8c521a999b3123b282552f))
* **main:** release 1.0.1 ([0c306e3](https://github.com/openfoodfacts/open-prices/commit/0c306e372983c4b6ef65679bf7aed474bfd24d21))
* **main:** release 1.0.2 ([72d803b](https://github.com/openfoodfacts/open-prices/commit/72d803b34f6612e5c5a1912f6006998a62a7944f))
* **main:** release 1.0.3 ([fb949a3](https://github.com/openfoodfacts/open-prices/commit/fb949a3c337f921dae96ba4696d1c790ee293e88))
* **main:** release 1.1.0 ([#41](https://github.com/openfoodfacts/open-prices/issues/41)) ([954e0e7](https://github.com/openfoodfacts/open-prices/commit/954e0e7f5191b6b60a3876beb589a4cdb4c1108e))
* **main:** release 1.10.0 ([#139](https://github.com/openfoodfacts/open-prices/issues/139)) ([b36ab9f](https://github.com/openfoodfacts/open-prices/commit/b36ab9fc6651bb159170756cc81b94143cb75a7c))
* **main:** release 1.11.0 ([#141](https://github.com/openfoodfacts/open-prices/issues/141)) ([ea0f8e6](https://github.com/openfoodfacts/open-prices/commit/ea0f8e6f1c34faf6eb85678c83009275182eed0d))
* **main:** release 1.12.0 ([#145](https://github.com/openfoodfacts/open-prices/issues/145)) ([e343113](https://github.com/openfoodfacts/open-prices/commit/e343113b1e76520b417a31c5a275fe06abafd471))
* **main:** release 1.13.0 ([#151](https://github.com/openfoodfacts/open-prices/issues/151)) ([af856ea](https://github.com/openfoodfacts/open-prices/commit/af856ea5886b5c43c78127285b842e465908cf92))
* **main:** release 1.13.1 ([#159](https://github.com/openfoodfacts/open-prices/issues/159)) ([284a252](https://github.com/openfoodfacts/open-prices/commit/284a252ec6db7a86ed918d10f0d4071342b60b0b))
* **main:** release 1.14.0 ([#162](https://github.com/openfoodfacts/open-prices/issues/162)) ([1b8cd54](https://github.com/openfoodfacts/open-prices/commit/1b8cd547232be1929f03bedf422006439d0ed177))
* **main:** release 1.15.0 ([#169](https://github.com/openfoodfacts/open-prices/issues/169)) ([3d006b5](https://github.com/openfoodfacts/open-prices/commit/3d006b55162c53a34b0dda3e2c7e9c77ca825e30))
* **main:** release 1.16.0 ([#175](https://github.com/openfoodfacts/open-prices/issues/175)) ([2f039fe](https://github.com/openfoodfacts/open-prices/commit/2f039fe5138d3dea57807baa82bb0ba5238b305e))
* **main:** release 1.17.0 ([#186](https://github.com/openfoodfacts/open-prices/issues/186)) ([cf82069](https://github.com/openfoodfacts/open-prices/commit/cf8206932a900877981773418758d413b27e9503))
* **main:** release 1.18.0 ([#189](https://github.com/openfoodfacts/open-prices/issues/189)) ([8019beb](https://github.com/openfoodfacts/open-prices/commit/8019bebdd2191761af8c0baee48924d0420fa242))
* **main:** release 1.19.0 ([#196](https://github.com/openfoodfacts/open-prices/issues/196)) ([55b1e2e](https://github.com/openfoodfacts/open-prices/commit/55b1e2e2320dbc07e1154956f9fbd163c7b48c80))
* **main:** release 1.2.0 ([#55](https://github.com/openfoodfacts/open-prices/issues/55)) ([3f61b06](https://github.com/openfoodfacts/open-prices/commit/3f61b069f57f84af1347219b3ae2c1a1b69d63d1))
* **main:** release 1.2.1 ([#75](https://github.com/openfoodfacts/open-prices/issues/75)) ([25fdec8](https://github.com/openfoodfacts/open-prices/commit/25fdec8f23894fabb668f53f83af7d67880afe64))
* **main:** release 1.20.0 ([#211](https://github.com/openfoodfacts/open-prices/issues/211)) ([5dd11b0](https://github.com/openfoodfacts/open-prices/commit/5dd11b0b154e3e2812ce7d405e6b4bbf60acfba6))
* **main:** release 1.3.0 ([#86](https://github.com/openfoodfacts/open-prices/issues/86)) ([8b98d0d](https://github.com/openfoodfacts/open-prices/commit/8b98d0d062c47868c7bdf4940a1076ecda52ef57))
* **main:** release 1.4.0 ([#99](https://github.com/openfoodfacts/open-prices/issues/99)) ([4c355ce](https://github.com/openfoodfacts/open-prices/commit/4c355cece2e202b2b9ad07dea8817ab227340f80))
* **main:** release 1.4.1 ([#101](https://github.com/openfoodfacts/open-prices/issues/101)) ([1c51e73](https://github.com/openfoodfacts/open-prices/commit/1c51e734a6b37cea5c7f7e4c09de37dda122048b))
* **main:** release 1.4.2 ([#102](https://github.com/openfoodfacts/open-prices/issues/102)) ([3ed09e2](https://github.com/openfoodfacts/open-prices/commit/3ed09e21639596c460573c13a72694703f3fe3df))
* **main:** release 1.5.0 ([#105](https://github.com/openfoodfacts/open-prices/issues/105)) ([4bfc6b9](https://github.com/openfoodfacts/open-prices/commit/4bfc6b91d3e546da19184a258100570fcf9abdda))
* **main:** release 1.6.0 ([#112](https://github.com/openfoodfacts/open-prices/issues/112)) ([7f006ab](https://github.com/openfoodfacts/open-prices/commit/7f006abed633c5dad9a55c5af938119c45e6ba12))
* **main:** release 1.6.1 ([#117](https://github.com/openfoodfacts/open-prices/issues/117)) ([970ff2c](https://github.com/openfoodfacts/open-prices/commit/970ff2c2cfc55c57cda21e79b15d891e5dce9f4b))
* **main:** release 1.7.0 ([#120](https://github.com/openfoodfacts/open-prices/issues/120)) ([27b7f0f](https://github.com/openfoodfacts/open-prices/commit/27b7f0faac4642f44657ca4668c99c11b891e1f9))
* **main:** release 1.8.0 ([#128](https://github.com/openfoodfacts/open-prices/issues/128)) ([e3acac0](https://github.com/openfoodfacts/open-prices/commit/e3acac0b9fb7c29582661fe73351f88b85fd7e3b))
* **main:** release 1.9.0 ([#133](https://github.com/openfoodfacts/open-prices/issues/133)) ([8c32836](https://github.com/openfoodfacts/open-prices/commit/8c32836382c46ea71eb7055eb9c7cc22866a3cfd))
* **main:** release 1.9.1 ([#136](https://github.com/openfoodfacts/open-prices/issues/136)) ([415336c](https://github.com/openfoodfacts/open-prices/commit/415336cbd5b21c35ed3985856603b0d3919d1476))
* make migration files available in dev ([494bb96](https://github.com/openfoodfacts/open-prices/commit/494bb96564830d4557c935e54fac8d105238e73d))
* migrate before deployment ([#52](https://github.com/openfoodfacts/open-prices/issues/52)) ([bb91bfc](https://github.com/openfoodfacts/open-prices/commit/bb91bfc4242a5ea541856f0332c5519a0d01deeb))
* rename schemas to clarify ([#146](https://github.com/openfoodfacts/open-prices/issues/146)) ([e0e3896](https://github.com/openfoodfacts/open-prices/commit/e0e3896777b84b1d572a2a82056f7247aed49e3e))
* replace venv with poetry ([#54](https://github.com/openfoodfacts/open-prices/issues/54)) ([249c092](https://github.com/openfoodfacts/open-prices/commit/249c09286a0062f2e0f153e8b2a2cc86acc1c3b3))
* **tutorial:** fix OpenStreetMap name ([#168](https://github.com/openfoodfacts/open-prices/issues/168)) ([180c6e6](https://github.com/openfoodfacts/open-prices/commit/180c6e64a6285b5846d0adc61aeb2abcf49cd395))
* update tutorial to add a price ([#157](https://github.com/openfoodfacts/open-prices/issues/157)) ([0ebbbe0](https://github.com/openfoodfacts/open-prices/commit/0ebbbe0c9c41dc83377366f29ada964cb5a487b6))
* Welcome users ([#173](https://github.com/openfoodfacts/open-prices/issues/173)) ([d59d1da](https://github.com/openfoodfacts/open-prices/commit/d59d1da77c5eda449a997c863195e900433a41ee))

## [1.20.0](https://github.com/openfoodfacts/open-prices/compare/v1.19.0...v1.20.0) (2024-02-21)


### Features

* new Product.brands_tags array field ([#207](https://github.com/openfoodfacts/open-prices/issues/207)) ([ba5b917](https://github.com/openfoodfacts/open-prices/commit/ba5b91711fe5585a46588219d68c763cf49ef57e))
* new Product.categories_tags array field ([#192](https://github.com/openfoodfacts/open-prices/issues/192)) ([e9d73ae](https://github.com/openfoodfacts/open-prices/commit/e9d73ae194629f52509a3098e88858536530e1d2))
* new Product.labels_tags array field ([#208](https://github.com/openfoodfacts/open-prices/issues/208)) ([95aa5fb](https://github.com/openfoodfacts/open-prices/commit/95aa5fb467011c2f566b7315b715c212de665056))


### Bug Fixes

* normalize all tags values ([9402bbb](https://github.com/openfoodfacts/open-prices/commit/9402bbb7dcbcfa44c65ce45639865ec91bd2e172))

## [1.19.0](https://github.com/openfoodfacts/open-prices/compare/v1.18.0...v1.19.0) (2024-02-08)


### Features

* new DELETE proofs endpoint ([#197](https://github.com/openfoodfacts/open-prices/issues/197)) ([6066982](https://github.com/openfoodfacts/open-prices/commit/6066982a0d31458fe65ab23b8c503e86280a424c))
* new Product.product_quantity_unit field ([#194](https://github.com/openfoodfacts/open-prices/issues/194)) ([aa353bf](https://github.com/openfoodfacts/open-prices/commit/aa353bfa4a9730fd0fef1092e92fe5f070761bf5))


### Bug Fixes

* fix tests following addition of Price.id field in schema. ref [#179](https://github.com/openfoodfacts/open-prices/issues/179) ([2818540](https://github.com/openfoodfacts/open-prices/commit/2818540040943bf56741909c8dbc7511564bcea5))

## [1.18.0](https://github.com/openfoodfacts/open-prices/compare/v1.17.0...v1.18.0) (2024-02-06)


### Features

* new DELETE prices endpoint ([#179](https://github.com/openfoodfacts/open-prices/issues/179)) ([35d9f6e](https://github.com/openfoodfacts/open-prices/commit/35d9f6e96e65102af34382d03670f5e6bb55a761))
* new user.is_moderator field ([#183](https://github.com/openfoodfacts/open-prices/issues/183)) ([450305b](https://github.com/openfoodfacts/open-prices/commit/450305ba7c0868b2649a1b66e2867efa9632b1a1))


### Bug Fixes

* fix migration parent id. ref [#183](https://github.com/openfoodfacts/open-prices/issues/183) ([c62c52a](https://github.com/openfoodfacts/open-prices/commit/c62c52a33d1dde92e1e16f676afd9b79e27a365d))

## [1.17.0](https://github.com/openfoodfacts/open-prices/compare/v1.16.0...v1.17.0) (2024-02-04)


### Features

* add filter on Proof.price_count field ([#187](https://github.com/openfoodfacts/open-prices/issues/187)) ([0068cd5](https://github.com/openfoodfacts/open-prices/commit/0068cd56c4b585e95d02f885911de5bd88556c31))
* add proof.price_count to keep track of number of prices ([#185](https://github.com/openfoodfacts/open-prices/issues/185)) ([1637f36](https://github.com/openfoodfacts/open-prices/commit/1637f362a0353801c3813da29709f3c202fea31c))

## [1.16.0](https://github.com/openfoodfacts/open-prices/compare/v1.15.0...v1.16.0) (2024-01-31)


### Features

* add an endpoint to delete a session ([#174](https://github.com/openfoodfacts/open-prices/issues/174)) ([a2955dc](https://github.com/openfoodfacts/open-prices/commit/a2955dc130c4edaa05177682a16c61a075615110))


### Bug Fixes

* use opsession instead of session as cookie name ([#177](https://github.com/openfoodfacts/open-prices/issues/177)) ([dfd3e6a](https://github.com/openfoodfacts/open-prices/commit/dfd3e6ad18960b4560fdceb74171651256219fd4))


### Technical

* add tutorial for multiple products (shop shelf) ([#176](https://github.com/openfoodfacts/open-prices/issues/176)) ([ab33fc2](https://github.com/openfoodfacts/open-prices/commit/ab33fc21b13fa1403d8720640749918fa2fec2ff))
* Welcome users ([#173](https://github.com/openfoodfacts/open-prices/issues/173)) ([d59d1da](https://github.com/openfoodfacts/open-prices/commit/d59d1da77c5eda449a997c863195e900433a41ee))

## [1.15.0](https://github.com/openfoodfacts/open-prices/compare/v1.14.0...v1.15.0) (2024-01-26)


### Features

* **price:** add filter on created field ([689d4ab](https://github.com/openfoodfacts/open-prices/commit/689d4abc32ac487863985a896f58d36149dcc3f0))


### Bug Fixes

* fix email sign-in ([#170](https://github.com/openfoodfacts/open-prices/issues/170)) ([69d65c0](https://github.com/openfoodfacts/open-prices/commit/69d65c0278092bd43f461caa1913c891fee5174b))


### Technical

* **tutorial:** fix OpenStreetMap name ([#168](https://github.com/openfoodfacts/open-prices/issues/168)) ([180c6e6](https://github.com/openfoodfacts/open-prices/commit/180c6e64a6285b5846d0adc61aeb2abcf49cd395))

## [1.14.0](https://github.com/openfoodfacts/open-prices/compare/v1.13.1...v1.14.0) (2024-01-25)


### Features

* add price.price_is_discounted field ([#163](https://github.com/openfoodfacts/open-prices/issues/163)) ([a73e460](https://github.com/openfoodfacts/open-prices/commit/a73e4606846e08261a9cc00d1d56fa82c5d23382))


### Bug Fixes

* fix AttributeError in fetch_product_openfoodfacts_details ([#161](https://github.com/openfoodfacts/open-prices/issues/161)) ([ffd9d65](https://github.com/openfoodfacts/open-prices/commit/ffd9d65bef7e744bdf6e3171e5cc6a3315287035))
* fix parsing bug in import_product_db ([#164](https://github.com/openfoodfacts/open-prices/issues/164)) ([40f2c2a](https://github.com/openfoodfacts/open-prices/commit/40f2c2afd094eef225ac8af3a1d89bd34d970e25))

## [1.13.1](https://github.com/openfoodfacts/open-prices/compare/v1.13.0...v1.13.1) (2024-01-24)


### Technical

* update tutorial to add a price ([#157](https://github.com/openfoodfacts/open-prices/issues/157)) ([0ebbbe0](https://github.com/openfoodfacts/open-prices/commit/0ebbbe0c9c41dc83377366f29ada964cb5a487b6))

## [1.13.0](https://github.com/openfoodfacts/open-prices/compare/v1.12.0...v1.13.0) (2024-01-19)


### Features

* add user sessions ([#149](https://github.com/openfoodfacts/open-prices/issues/149)) ([a23977e](https://github.com/openfoodfacts/open-prices/commit/a23977e2b1943ecda64fccb22f3b399121c5ab89)), closes [#148](https://github.com/openfoodfacts/open-prices/issues/148)
* paginate, filter & order proofs ([#150](https://github.com/openfoodfacts/open-prices/issues/150)) ([ed53599](https://github.com/openfoodfacts/open-prices/commit/ed535992b4dc5228a82efe4163125dc45a942b18))


### Technical

* add fr landing page ([#155](https://github.com/openfoodfacts/open-prices/issues/155)) ([c163bfd](https://github.com/openfoodfacts/open-prices/commit/c163bfda88c6dd842ce0938bae43c3de69ec3a3e))

## [1.12.0](https://github.com/openfoodfacts/open-prices/compare/v1.11.0...v1.12.0) (2024-01-14)


### Features

* add user.price_count to keep track of number of prices ([#143](https://github.com/openfoodfacts/open-prices/issues/143)) ([0f13566](https://github.com/openfoodfacts/open-prices/commit/0f135668cc949c5d19d4fa0bbb6d5bb396576428))
* **auth:** avoid recreating existing user on login ([#144](https://github.com/openfoodfacts/open-prices/issues/144)) ([502539c](https://github.com/openfoodfacts/open-prices/commit/502539cfbbc06a70912ee153744658526f4dd6a4))
* users GET endpoint ([#147](https://github.com/openfoodfacts/open-prices/issues/147)) ([6fdb640](https://github.com/openfoodfacts/open-prices/commit/6fdb640ade463d35356f8c6dfde56808520ebe00))


### Bug Fixes

* fix locations GET filters. ref [#138](https://github.com/openfoodfacts/open-prices/issues/138) ([3d75e16](https://github.com/openfoodfacts/open-prices/commit/3d75e165d76b74e1ca352c080533d11cc66e0699))


### Technical

* rename schemas to clarify ([#146](https://github.com/openfoodfacts/open-prices/issues/146)) ([e0e3896](https://github.com/openfoodfacts/open-prices/commit/e0e3896777b84b1d572a2a82056f7247aed49e3e))

## [1.11.0](https://github.com/openfoodfacts/open-prices/compare/v1.10.0...v1.11.0) (2024-01-14)


### Features

* add location filter on price_count ([#142](https://github.com/openfoodfacts/open-prices/issues/142)) ([1237687](https://github.com/openfoodfacts/open-prices/commit/12376873395eedebcd9f0246c9a7cb5ebffa9ff7))
* add location.price_count to keep track of number of prices ([#140](https://github.com/openfoodfacts/open-prices/issues/140)) ([817663f](https://github.com/openfoodfacts/open-prices/commit/817663f4d2564fb3e0b3e0ba913652ac934a7b74))

## [1.10.0](https://github.com/openfoodfacts/open-prices/compare/v1.9.1...v1.10.0) (2024-01-13)


### Features

* locations GET endpoint ([#138](https://github.com/openfoodfacts/open-prices/issues/138)) ([300697f](https://github.com/openfoodfacts/open-prices/commit/300697f0f7c12ae308a5e0a04cd5515afdda720f))

## [1.9.1](https://github.com/openfoodfacts/open-prices/compare/v1.9.0...v1.9.1) (2024-01-12)


### Bug Fixes

* add missing filter on Product.product_id field. ref [#134](https://github.com/openfoodfacts/open-prices/issues/134) ([0ab9f9d](https://github.com/openfoodfacts/open-prices/commit/0ab9f9d286e83c926ece1e8719ab2323a88b1596))

## [1.9.0](https://github.com/openfoodfacts/open-prices/compare/v1.8.0...v1.9.0) (2024-01-11)


### Features

* add product filter on price_count ([#134](https://github.com/openfoodfacts/open-prices/issues/134)) ([3f687d2](https://github.com/openfoodfacts/open-prices/commit/3f687d257f8470a74fadf439731cd8c7201d8ae9))


### Bug Fixes

* always return proof.file_path for proof uploaded by the user ([#132](https://github.com/openfoodfacts/open-prices/issues/132)) ([fe14346](https://github.com/openfoodfacts/open-prices/commit/fe14346286fd5b645d610598bc3f70e5d8e8d831))

## [1.8.0](https://github.com/openfoodfacts/open-prices/compare/v1.7.0...v1.8.0) (2024-01-11)


### Features

* add price.price_per field ([#127](https://github.com/openfoodfacts/open-prices/issues/127)) ([5740271](https://github.com/openfoodfacts/open-prices/commit/57402714cb0eee7962d48d340da07e76115ffe33))
* add price.price_without_discount field ([#130](https://github.com/openfoodfacts/open-prices/issues/130)) ([5e3be73](https://github.com/openfoodfacts/open-prices/commit/5e3be7309572bd2082023f5775f16c34875bfedc))
* add product.price_count field to keep track of number of prices ([#129](https://github.com/openfoodfacts/open-prices/issues/129)) ([73b32e6](https://github.com/openfoodfacts/open-prices/commit/73b32e69377075e24d4768503c1530c483f9115e))
* add proof object in price response ([#131](https://github.com/openfoodfacts/open-prices/issues/131)) ([450b82e](https://github.com/openfoodfacts/open-prices/commit/450b82eb7d4da22d06eda4e9a29662a42e3a1a47))


### Bug Fixes

* add index on products.price_count field ([9fdfdcd](https://github.com/openfoodfacts/open-prices/commit/9fdfdcd14fc8322697f6d35a27846c310d552122))


### Technical

* add typing information ([cc5e383](https://github.com/openfoodfacts/open-prices/commit/cc5e383c88bfb9fd69a309230ad691f3b1ac5757))

## [1.7.0](https://github.com/openfoodfacts/open-prices/compare/v1.6.1...v1.7.0) (2024-01-10)


### Features

* add proof.is_public field ([#126](https://github.com/openfoodfacts/open-prices/issues/126)) ([20a4b16](https://github.com/openfoodfacts/open-prices/commit/20a4b16651467c82c134f5e5532e3b44a23802b0))
* import product DB every day ([#119](https://github.com/openfoodfacts/open-prices/issues/119)) ([b60c3ac](https://github.com/openfoodfacts/open-prices/commit/b60c3ac867d972f31a2c8dd731246d21437e2ecc))
* products GET endpoint ([#122](https://github.com/openfoodfacts/open-prices/issues/122)) ([f80d80b](https://github.com/openfoodfacts/open-prices/commit/f80d80bf6370f80da5fe4eaa6551a92b01459e88))


### Bug Fixes

* add --batch-size param to CLI command ([dca9098](https://github.com/openfoodfacts/open-prices/commit/dca9098e949c538e811ecb34a3439ad79137212c))
* fix db error ([#125](https://github.com/openfoodfacts/open-prices/issues/125)) ([57e4adb](https://github.com/openfoodfacts/open-prices/commit/57e4adb41bf29ef94fc5542e3179141f28727c09))
* fix duplicate key error due to duplicate products ([bd6ff9c](https://github.com/openfoodfacts/open-prices/commit/bd6ff9c8b2d531a83469c232988a6c0352583887))
* fix product_quantity DB error ([8196bc2](https://github.com/openfoodfacts/open-prices/commit/8196bc238b645d3f22d50e87bf3ba3d038fa7f85))
* fix product.unique_scans_n server_default ([54202d0](https://github.com/openfoodfacts/open-prices/commit/54202d002aad78f0ab3adf036f8eb8b1f7f27403))
* fix unique_scans_n null values ([b967d5a](https://github.com/openfoodfacts/open-prices/commit/b967d5a4eb3a09f93aab4562f7c052d8db7f684a))

## [1.6.1](https://github.com/openfoodfacts/open-prices/compare/v1.6.0...v1.6.1) (2024-01-03)


### Bug Fixes

* improve price fetch performance ([#118](https://github.com/openfoodfacts/open-prices/issues/118)) ([1b65ea2](https://github.com/openfoodfacts/open-prices/commit/1b65ea22e31fdf38bcbadb58314e200ff095964c))


### Technical

* add tutorial + improve main doc page ([#116](https://github.com/openfoodfacts/open-prices/issues/116)) ([a01a5a0](https://github.com/openfoodfacts/open-prices/commit/a01a5a0b043954fb0f5b7c7d078cfed5c91e55fb))

## [1.6.0](https://github.com/openfoodfacts/open-prices/compare/v1.5.0...v1.6.0) (2023-12-31)


### Features

* add price filters on category_tag, labels_tags & origins_tags ([#113](https://github.com/openfoodfacts/open-prices/issues/113)) ([2a1e350](https://github.com/openfoodfacts/open-prices/commit/2a1e350e7ecc5bb6b3aaa0d9042f96a6153c219e))


### Technical

* add a link to the frontend repo ([#111](https://github.com/openfoodfacts/open-prices/issues/111)) ([cd2f34b](https://github.com/openfoodfacts/open-prices/commit/cd2f34b90d454ae708e08fb5994b0cecb256e728))

## [1.5.0](https://github.com/openfoodfacts/open-prices/compare/v1.4.2...v1.5.0) (2023-12-29)


### Features

* add endpoint to retrieve location by osm data ([#108](https://github.com/openfoodfacts/open-prices/issues/108)) ([b317014](https://github.com/openfoodfacts/open-prices/commit/b3170148fb4585448de82336fcb871c315228130))
* add endpoint to retrieve product by code ([#106](https://github.com/openfoodfacts/open-prices/issues/106)) ([70f4567](https://github.com/openfoodfacts/open-prices/commit/70f4567bf5a97d7014064bae2b0454e04cd6f7e1))
* add price.origins_tags field ([#110](https://github.com/openfoodfacts/open-prices/issues/110)) ([46e0c7f](https://github.com/openfoodfacts/open-prices/commit/46e0c7fc8de9bf66dd401786cfd83fc7468f6584))
* return Price.owner info ([6e922f3](https://github.com/openfoodfacts/open-prices/commit/6e922f30029a9f9558ff070d3dc7c4330dd7e08f))


### Technical

* improve landing page ([#109](https://github.com/openfoodfacts/open-prices/issues/109)) ([ee2cbd8](https://github.com/openfoodfacts/open-prices/commit/ee2cbd869f25157204d942db3ce2c3e17b4439b5))

## [1.4.2](https://github.com/openfoodfacts/open-prices/compare/v1.4.1...v1.4.2) (2023-12-23)


### Bug Fixes

* better fetch location city from OSM. ref [#38](https://github.com/openfoodfacts/open-prices/issues/38) ([c37e7a6](https://github.com/openfoodfacts/open-prices/commit/c37e7a6e85b4999622cd503d7f65481f69050540))

## [1.4.1](https://github.com/openfoodfacts/open-prices/compare/v1.4.0...v1.4.1) (2023-12-23)


### Bug Fixes

* Product.brands should be a string. ref [#93](https://github.com/openfoodfacts/open-prices/issues/93) ([7bbf1fc](https://github.com/openfoodfacts/open-prices/commit/7bbf1fcdf470bf74546ac740870694017b1a35a1))

## [1.4.0](https://github.com/openfoodfacts/open-prices/compare/v1.3.0...v1.4.0) (2023-12-23)


### Features

* add extra filters on GET /prices ([#100](https://github.com/openfoodfacts/open-prices/issues/100)) ([27edae3](https://github.com/openfoodfacts/open-prices/commit/27edae3db6fb00b352192b3e9cdb30f05d6c87e2))
* ask for proof type when creating ([#95](https://github.com/openfoodfacts/open-prices/issues/95)) ([529cdce](https://github.com/openfoodfacts/open-prices/commit/529cdcebb75d95f8f1e3e5596da36cdc51c8b444))
* manage webp proof uploads ([#98](https://github.com/openfoodfacts/open-prices/issues/98)) ([830315b](https://github.com/openfoodfacts/open-prices/commit/830315bff181761eb9c015d931471f81db9a429b))
* new Product.brands field ([#93](https://github.com/openfoodfacts/open-prices/issues/93)) ([fd359dc](https://github.com/openfoodfacts/open-prices/commit/fd359dc3b6635455e21c1df8393559d0a7c62224))

## [1.3.0](https://github.com/openfoodfacts/open-prices/compare/v1.2.1...v1.3.0) (2023-12-18)


### Features

* add openapi tags on endpoints ([#88](https://github.com/openfoodfacts/open-prices/issues/88)) ([e7b0c14](https://github.com/openfoodfacts/open-prices/commit/e7b0c14f88e8ae11279ffe7abed06172fda1998b))
* add Price.product_name field ([#83](https://github.com/openfoodfacts/open-prices/issues/83)) ([36d551f](https://github.com/openfoodfacts/open-prices/commit/36d551f441c2cbe83c76680a0f69e98c34a963c4))
* add relationship objects in response of GET /prices ([#92](https://github.com/openfoodfacts/open-prices/issues/92)) ([2156690](https://github.com/openfoodfacts/open-prices/commit/21566904373fde48a4b5f5a7af11450bf2606896))
* add sorting on GET /prices ([#90](https://github.com/openfoodfacts/open-prices/issues/90)) ([7139ec9](https://github.com/openfoodfacts/open-prices/commit/7139ec950fd44d42d9d6e3a6816c579ca91a4dde))
* add vue.js frontend on /app ([ca38cbf](https://github.com/openfoodfacts/open-prices/commit/ca38cbf0fd5222be59c53e650ea114d249c72834))


### Bug Fixes

* fix ProofCreate schema ([ed34567](https://github.com/openfoodfacts/open-prices/commit/ed345675a414a6f6aea43036de52a914239f9fc6))


### Technical

* make migration files available in dev ([494bb96](https://github.com/openfoodfacts/open-prices/commit/494bb96564830d4557c935e54fac8d105238e73d))

## [1.2.1](https://github.com/openfoodfacts/open-prices/compare/v1.2.0...v1.2.1) (2023-12-04)


### Bug Fixes

* add /api/v1 prefix to all relevant routes ([#74](https://github.com/openfoodfacts/open-prices/issues/74)) ([353e59f](https://github.com/openfoodfacts/open-prices/commit/353e59fb772c3067a1db5db4ecd8d6ad3fe49e60))
* bump release please version ([a37e7da](https://github.com/openfoodfacts/open-prices/commit/a37e7daf66548b3c168491d7c68585ed4753c90e))
* fix github config ([7edfa8d](https://github.com/openfoodfacts/open-prices/commit/7edfa8dd9b777c50be2f4f78aa43ef87dd7c93e2))
* fix release please ([#78](https://github.com/openfoodfacts/open-prices/issues/78)) ([86bb591](https://github.com/openfoodfacts/open-prices/commit/86bb5911758c359d6e2218ac836191f58b91fc4f))

## [1.2.0](https://github.com/openfoodfacts/open-prices/compare/v1.1.0...v1.2.0) (2023-11-27)


### Features

* add CORS configuration ([#62](https://github.com/openfoodfacts/open-prices/issues/62)) ([79de31b](https://github.com/openfoodfacts/open-prices/commit/79de31bb867c1ea945adf8bab6f12d841012d207))
* add labels_tags field ([ea2bdb0](https://github.com/openfoodfacts/open-prices/commit/ea2bdb07e66a6c302a929a6f1ca348f3f5bf5a54))
* add Proof.type field ([#68](https://github.com/openfoodfacts/open-prices/issues/68)) ([d211c0a](https://github.com/openfoodfacts/open-prices/commit/d211c0a8b920bc8dc1b9e19c6af0995fed9c15eb))
* add support for cookie authentication ([9e8413d](https://github.com/openfoodfacts/open-prices/commit/9e8413d83ed1916cf170a0d1c286a4990adcd540))
* additional tests on Price create ([#60](https://github.com/openfoodfacts/open-prices/issues/60)) ([bcbcc2a](https://github.com/openfoodfacts/open-prices/commit/bcbcc2aa96767e5ce5abbcb1155f4b5208236e71))
* allow to upload price of barcode-less products ([#53](https://github.com/openfoodfacts/open-prices/issues/53)) ([d44d86d](https://github.com/openfoodfacts/open-prices/commit/d44d86df2829b62db5441904a0644f062923cde3))
* simply Price.currency validation ([#67](https://github.com/openfoodfacts/open-prices/issues/67)) ([d7dfb0c](https://github.com/openfoodfacts/open-prices/commit/d7dfb0cbb3d8e8efeb2f5e6b92cffb5296ab9863))


### Bug Fixes

* add image serving ([5808b7a](https://github.com/openfoodfacts/open-prices/commit/5808b7a1effad8ccccdf88681f5a31aa2c77a891))
* CORS: revert configuration. add openfoodfacts-explorer to whitelist ([e3e9098](https://github.com/openfoodfacts/open-prices/commit/e3e9098a766785833500f4bcd0db545f4a374bbd))
* CORS: temporarily allow all origins in deployed envs. ref [#65](https://github.com/openfoodfacts/open-prices/issues/65) ([06f2560](https://github.com/openfoodfacts/open-prices/commit/06f2560906f64ceb5add4d850cb15ec15a98b425))
* fix labels_tags field validator ([#69](https://github.com/openfoodfacts/open-prices/issues/69)) ([5f23977](https://github.com/openfoodfacts/open-prices/commit/5f23977116d846acf288a031f70da0adac5ce34f))
* improve landing page ([#71](https://github.com/openfoodfacts/open-prices/issues/71)) ([ec79ccc](https://github.com/openfoodfacts/open-prices/commit/ec79ccc3ff1eac44e65b98ed2e3561227648e674))
* lint last alembic version ([1b0667d](https://github.com/openfoodfacts/open-prices/commit/1b0667d09b19c4dc531c74eabdec85ec44caa23c))
* return 201 instead of 200 on price (& proof) create ([#66](https://github.com/openfoodfacts/open-prices/issues/66)) ([af543cf](https://github.com/openfoodfacts/open-prices/commit/af543cf924f7502000d13b369717d7c22967d980))
* use time.sleep instead of asyncio.sleep in non-corountine function ([1ccffd6](https://github.com/openfoodfacts/open-prices/commit/1ccffd6f5dfb22342bea65f63cb2cde39d5ac352))

## [1.1.0](https://github.com/openfoodfacts/open-prices/compare/v1.0.3...v1.1.0) (2023-11-22)


### Features

* fetch location data from OpenStreetMap Nominatim ([#38](https://github.com/openfoodfacts/open-prices/issues/38)) ([2044e6b](https://github.com/openfoodfacts/open-prices/commit/2044e6bdc287e361e891505dca55df8ce9140082))
* fetch product data from OpenFoodFacts ([#49](https://github.com/openfoodfacts/open-prices/issues/49)) ([cc5a778](https://github.com/openfoodfacts/open-prices/commit/cc5a778d11bb0596582c488614b45c176ea7b123))
* GET /locations/id endpoint to get location details ([#37](https://github.com/openfoodfacts/open-prices/issues/37)) ([4a4eca1](https://github.com/openfoodfacts/open-prices/commit/4a4eca1c1a8fc4e618d189f66a6e2bea5467c6d4))
* GET /products/id endpoint to get product details ([#46](https://github.com/openfoodfacts/open-prices/issues/46)) ([74f011c](https://github.com/openfoodfacts/open-prices/commit/74f011ce1d112445f18a132de060edf612683e53))
* on Price create, create (or get) Location, and link them ([#36](https://github.com/openfoodfacts/open-prices/issues/36)) ([003de11](https://github.com/openfoodfacts/open-prices/commit/003de11bb2ffc30e0e4af5631b1aa1fabc24a763))
* on Price create, create (or get) Product, and link them ([#45](https://github.com/openfoodfacts/open-prices/issues/45)) ([71cf40a](https://github.com/openfoodfacts/open-prices/commit/71cf40ac914599d7884f848ae09dde02402cf1c7))
* simple Location model ([#35](https://github.com/openfoodfacts/open-prices/issues/35)) ([32562ad](https://github.com/openfoodfacts/open-prices/commit/32562adcf52544a0ac388bdefa7df0cccdc3fb67))
* simple Product model ([#44](https://github.com/openfoodfacts/open-prices/issues/44)) ([2bfa8f6](https://github.com/openfoodfacts/open-prices/commit/2bfa8f682148b97299be2c7e483e16e93d743d0c))


### Bug Fixes

* fix landing page ([cf9bb9d](https://github.com/openfoodfacts/open-prices/commit/cf9bb9d44c324e7b7a016be9ff2e1fdc23795917))
* fix some typos in the landing page ([#51](https://github.com/openfoodfacts/open-prices/issues/51)) ([e5fee84](https://github.com/openfoodfacts/open-prices/commit/e5fee84246304e375c3fa0421e08cdd53ba07ad1))

## [1.0.3](https://github.com/openfoodfacts/open-prices/compare/v1.0.2...v1.0.3) (2023-11-20)


### Bug Fixes

* fix container deploy config ([36c4f1b](https://github.com/openfoodfacts/open-prices/commit/36c4f1b060045a98d9a00065664d945d3cd7e5b1))

## [1.0.2](https://github.com/openfoodfacts/open-prices/compare/v1.0.1...v1.0.2) (2023-11-16)


### Bug Fixes

* add prod env config ([8ced9d1](https://github.com/openfoodfacts/open-prices/commit/8ced9d17b1e7c2d56880cdff743fe81bf6c214b6))

## [1.0.1](https://github.com/openfoodfacts/open-prices/compare/v1.0.0...v1.0.1) (2023-11-16)


### Bug Fixes

* transform async func into func ([22a5f0d](https://github.com/openfoodfacts/open-prices/commit/22a5f0d32c44151b6816987c87829877d54ab798))

## 1.0.0 (2023-11-16)


### Features

* add a route to get all user proofs ([c4b6a7a](https://github.com/openfoodfacts/open-prices/commit/c4b6a7aa4661bb4bc2e632aa9f6aa3ed321a8363))
* add advanced filtering on GET /prices ([#29](https://github.com/openfoodfacts/open-prices/issues/29)) ([9b52406](https://github.com/openfoodfacts/open-prices/commit/9b52406167b8338499274157dbe2690fc962af27))
* add pagination on GET /prices ([#28](https://github.com/openfoodfacts/open-prices/issues/28)) ([4e39b71](https://github.com/openfoodfacts/open-prices/commit/4e39b712e12a6a3877c71acde768809c69b2c138))
* add proof support ([19ee604](https://github.com/openfoodfacts/open-prices/commit/19ee604e702ae5ce5d5a05d6380a82ade547910c))
* authentication workflow and store user token ([#22](https://github.com/openfoodfacts/open-prices/issues/22)) ([81bab91](https://github.com/openfoodfacts/open-prices/commit/81bab912dca1b0c0c9305a794a19e8f23bd9148d))
* Price model ([#23](https://github.com/openfoodfacts/open-prices/issues/23)) ([56a853b](https://github.com/openfoodfacts/open-prices/commit/56a853bc6c5da2271821e9b6d8ecaab661a9d232))
* price POST endpoint ([#24](https://github.com/openfoodfacts/open-prices/issues/24)) ([0bf98ca](https://github.com/openfoodfacts/open-prices/commit/0bf98cab7da5cae0554458b4bc7d03b8af896aff))
* prices GET endpoint ([#26](https://github.com/openfoodfacts/open-prices/issues/26)) ([a769910](https://github.com/openfoodfacts/open-prices/commit/a769910b6aaded9c7f6c52942fdf93ba17a6e72c))
* User model ([#21](https://github.com/openfoodfacts/open-prices/issues/21)) ([556cc6f](https://github.com/openfoodfacts/open-prices/commit/556cc6f65ab25474c9be9ecd505ca99841906832))


### Bug Fixes

* add status endpoint ([b3ddad9](https://github.com/openfoodfacts/open-prices/commit/b3ddad955d80b18b47e8a6fc855692eba16b1f55))
* stop using global db, use get_db instead ([#30](https://github.com/openfoodfacts/open-prices/issues/30)) ([9739734](https://github.com/openfoodfacts/open-prices/commit/97397344b1e7ef7af17bc7a86445a651815a4f29))
* update docker-compose.yml to add postgres service ([0b5c8af](https://github.com/openfoodfacts/open-prices/commit/0b5c8af7f713fd4a48a6bf56e011aa57dd1be588))
* update pre-commit config ([5cc63f4](https://github.com/openfoodfacts/open-prices/commit/5cc63f4116aa85c42f22aeae7a7531d946efb950))
* use black + isort on all files ([877f3c6](https://github.com/openfoodfacts/open-prices/commit/877f3c6a4a57553ae9604722b81ddacd426d722a))
