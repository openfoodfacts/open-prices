# Contributing to Open Prices

## Introduction to developers

In this page you can find all the information you need to set up a local development environment and start contributing to the Open Prices backend.

* how to install the backend/API? see below
* more comfortable with the frontend? Check out [open-prices-frontend](https://github.com/openfoodfacts/open-prices-frontend)
* when you're ready, read [Before you open a pull request](#before-you-open-a-pull-request) below, then have a look at the [good first issues](https://github.com/openfoodfacts/open-prices/issues?q=is%3Aissue+is%3Aopen+sort%3Aupdated-desc+label%3A%22%F0%9F%8F%84%E2%80%8D%E2%99%80%EF%B8%8F+good+first+issue%22)

## Before you open a pull request

Open Prices is maintained by a small team, and every review takes time. To avoid wasted work on both sides:

1. **Start from an approved issue.** Pick an issue labeled [🏄‍♀️ good first issue](https://github.com/openfoodfacts/open-prices/issues?q=is%3Aissue+is%3Aopen+label%3A%22%F0%9F%8F%84%E2%80%8D%E2%99%80%EF%B8%8F+good+first+issue%22) or [help wanted](https://github.com/openfoodfacts/open-prices/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22), or comment on / open an issue first and wait for a maintainer to confirm the change is wanted and how to approach it.
2. **Pull requests not linked to an approved issue may be closed without review.** Exceptions: typo and documentation fixes.
3. **One issue at a time.** Finish (or drop) your current one before picking another.
4. **Use the app first.** Add a few prices and proofs on [prices.openfoodfacts.org](https://prices.openfoodfacts.org): knowing how contributors use Open Prices is the best way to make useful changes.

Not sure where to start? Ask in [#39](https://github.com/openfoodfacts/open-prices/issues/39).

## AI usage

AI tools are welcome, with a human in the loop:

* Disclose the tool and how you used it in the pull request template.
* You must understand, and be able to explain, every line you submit. Reviewers will ask.
* Stay within the scope of the issue: no unrequested refactors or extra features.
* Write issue and PR comments yourself, or at least read and edit them before posting.

Pull requests that look like unreviewed AI output will be closed.

## Tech stack

* Python 3.12
* [Django](https://www.djangoproject.com/) framework
* PostgreSQL database

## How to install on your local machine

see [INSTALL.md](INSTALL.md)

## Install pre-commit hooks

This repo uses [pre-commit](https://pre-commit.com) to enforce code styling, etc. To install it, run the following:

```
uv run pre-commit install
```

Now `pre-commit` will run automatically on `git commit` :)

## Write and run tests

You should create basic tests for each new feature or API change.

To run tests locally, just launch:

```
uv run --env-file .env python manage.py test
```

## Other useful commands

### Docker

```bash
# logs
docker compose logs -f api
docker compose logs -f scheduler
docker compose logs -f update-listener

# Django shell & database
docker compose exec api uv run python manage.py shell_plus
docker compose exec postgres psql -U postgres

# restart
docker compose restart nginx
```

### List packages

```bash
# list of packages installed
uv run pip list

# list packages to update
uv run pip list --outdated

# list packages to update (with pip-audit)
uv run pip-audit --strict --no-deps -r <(uv export --no-hashes --no-dev)
```

### Preview the docs locally

```bash
uv run mkdocs serve -a 127.0.0.1:8765
```

Open http://127.0.0.1:8765/ in your browser.

### Check the OpenAPI schema

Fails on any schema generation warning or error (also run in the CI):

```
uv run --env-file .env python manage.py spectacular --api-version api --validate --fail-on-warn --file /dev/null
```

### Generate the SQL schema image

```
uv run --env-file .env python manage.py graph_models -a -X ContentType,LogEntry,AbstractUser,AbstractBaseSession,Group,Permission,Success,Failure,Task,Schedule,OrmQ,User,Session -o docs/schema/schema.png
```

## Work with ML models

When uploading a proof, machine learning models are run asynchronously in the background, thanks to Django Q2.

However, it still requires a Triton server to be running, as well as a Gemini API key to be set in the environment variables.

Triton is used to:

- detect the proof type (`proof_classification`)
- detect price tags on the proof (`price_tag_detection`)

Gemini is used to:

- extract information from receipts (`receipt_extraction`)
- extract information from price tags (`price_tag_extraction`)

To run Triton, you should first clone the Robotoff repository.

Then, download the object detection models:
```bash
make dl-object-detection-models
```

Then, run the Triton server:

```bash
make up service=triton
```

You can check with `docker logs triton` that the server is running correctly.

For Gemini, the easiest way to set it up is to use the Gemini API. You can set your API key by overriding the `GEMINI_API_KEY` environment variable in your `.envrc` file:

```bash
export GEMINI_API_KEY=your_api_key_here
```

## How to launch OCR on previously uploaded images

OCR (through Google Cloud Vision) is launched on every new proof image. However, if you want to launch OCR on previously uploaded images, you can do so by running the following command:

```bash
make cli args='run_ocr'
```

To override existing OCR results, add the `--override` flag:

```bash
make cli args='run_ocr --override'
```

## How to run ML models

Sometimes, due to Triton or Gemini API being unavailable (or any other issue), ML models may fail to run. If you want to retry running the ML models, you can do so by running the following command:

```bash
make cli args='run_ml_models --apply'
```

Without `--apply`, the command runs in dry-run mode: it only prints the number of proofs & price tags to process.

This runs the following models, on the proofs & price tags that don't have their prediction yet:

- `proof_classification` (detect the proof type)
- `proof_price_tag_detection` (the object detection model that detects the spacial position of each price tag, only if the proof is a price tag)
- `proof_receipt_extraction` (Gemini extraction for receipt, if the proof is a receipt)
- `price_tag_classification` (classify the price tag image, only on the price tags that existed before the command started: the new ones are processed by the `PriceTag` `post_save` signal)
- `price_tag_extraction` (Gemini extraction of price tags, same as above)

The LLM models (`proof_receipt_extraction` & `price_tag_extraction`) skip the proofs whose user opted out (`ready_for_llm_processing` is `False`, see the "LLM opt-out" section in `docs/topics/ai/README.md`).

If you want to run only specific models, you can pass their names with the `--types` flag: only these models are run. You can pass multiple model names separated by commas. For example, to run only the `proof_classification` and `proof_price_tag_detection` models, you can run:

```bash
make cli args='run_ml_models --types proof_classification,proof_price_tag_detection --apply'
```
