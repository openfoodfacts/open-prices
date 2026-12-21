# API

## Documentation

### Links

- pre-prod: [https://prices.openfoodfacts.net/api/docs](https://prices.openfoodfacts.net/api/docs)
- production: [https://prices.openfoodfacts.org/api/docs](https://prices.openfoodfacts.org/api/docs)

### Environments

We have two environments:

- pre-production: for testing and staging
- production: for the live data. ⚠️ Please test your scripts on pre-production before running them on production.

### Authentication

- Some endpoints require authentication
- You will need to create an account on [Open Food Facts](https://world.openfoodfacts.org). Then generate a `token` through the dedicated Open Prices endpoint.
  - when switching from pre-production to production, the account stays the same, but you will need to generate a new token
- Authentication method: Bearer token in the `Authorization` header

### Rate limits

- Requests are rate limited per IP address: 2 requests per second on average (120 per minute), with up to ~120 requests at once
- Over the limit, the API returns `429 Too Many Requests` with a `Retry-After` header: wait that many seconds before retrying
- Clients that keep ignoring the `429` (more than 300 errors in 10 minutes) are blocked for a day
- Please set a `User-Agent` with your app name and a contact (e.g. `MyApp/1.0 (contact@example.com)`), so we can reach you if needed
- To get a lot of data, use the [daily exports](data.md) instead of paging through the API

## License

Make sure you comply with the OdBL licence, mentioning the source of your data, and ensuring to avoid combining non free data you can't release legally as open data. Another requirement is contributing back any product you add using this SDK.

## Reuse

see [Reuses](../community/reuses.md)
