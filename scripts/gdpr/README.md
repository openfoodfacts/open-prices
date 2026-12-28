# Uploading GDPR price data

## Context

One of our data sources is GDPR request to supermarkets (thanks to fidelity cards).

See https://wiki.openfoodfacts.org/GDPR_request

## List of supermarkets

|Supermarket|Data                       |Preprocessing|
|-----------|---------------------------|---|
|Auchan     |1 single file              ||
|Carrefour  |1 file with 2 tabs         |- merge files<br/>- skip discounts|
|E.Leclerc  |2 files                    |- merge files|
|Intermarché|1 single file              ||
|Picard     |1 file with multiple tables|- create seperate files<br>- merge files|

## Usage

### Step 1: get your API token from Open Prices

https://prices.openfoodfacts.org/api/docs#/auth/auth_create

### Step 2: upload a proof

In Postman, send a `POST` request to `/api/v1/proofs/upload` on the same Open Prices server you used in Step 1.
In Postman, clear any saved session cookie for the Open Prices domain before using your token. Under **Authorization**, select **Bearer Token** and paste the `access_token` from Step 1. If you send neither a token nor a session cookie, the upload is anonymous.

Under **Body** → **form-data**, add these two fields. The keys are case-sensitive: **File** is the field type, not the key.

| Key | Postman field type | Value |
| --- | --- | --- |
| `file` | File | Select your proof file with personal details removed. |
| `type` | Text | `GDPR_REQUEST` |

Check that the response's `owner` matches your user ID. If it does not, don't use the returned `id`. Clear the session cookie, upload the proof again with your token, and check `owner` again. Once it matches, use the new `id` as `PROOF_ID` in Step 4 on the same server.

### Step 3: get your file ready

If the data comes in different files, use the `merge_two_csv_files.py` script (details below).

The file must be a `.csv`.

### Step 4: upload your file

#### For each location

Depending on the source, you'll need to provide the correct `LOCATION` key, and provide the corresponding `LOCATION_OSM_ID` & `LOCATION_OSM_TYPE`. You can use https://www.openstreetmap.org to pinpoint the corresponding places.

Note: sometimes 2 locations share the same LOCATION key. An alternative is to split the file into multiple subfiles, and import them seperately.

#### Upload command

Use the token returned in Step 1.

```
FILEPATH=../data/Carrefour/Carte_Carrefour_NAME_merged.csv SOURCE=CARREFOUR LOCATION="City Jaures Grenoble" LOCATION_OSM_ID=1697821864 LOCATION_OSM_TYPE=NODE PROOF_ID=1234 API_ENDPOINT=https://prices.openfoodfacts.net/api/v1 API_TOKEN=username_token-hash uv run python scripts/gdpr/create_prices_from_gdpr_csv.py
```

Last changes when you're ready:
- replace the API_ENDPOINT with `https://prices.openfoodfacts.org/api/v1`
-  `DRY_RUN=False` to actually upload your data

## Other tools

### Merge two csv files

Script name: `merge_two_csv_files.csv`

Goal: merge and enrich data from the second csv file into the first csv file.

#### E.Leclerc

E.Leclerc returns 2 different files, one containing a list of receipts (with dates & locations - `liste_ticket.csv`), and the other a list of products with their receipt id (`_detail_ticket.csv`). So we need to first merge the 2 files into 1.
```
FILEPATH_1=liste_ticket.csv FILEPATH_2=detail_ticket.csv PIVOT_FIELD_NAME=ticket uv run python scripts/gdpr/merge_two_csv_files.py
```

#### Carrefour

For Carrefour, the file contains 2 tabs, 1 called "Tickets" and the other called "Remise".
```
FILEPATH_1=Carte_Carrefour_NAME_liste_tickets_Tickets.csv FILEPATH_2=Carte_Carrefour_NAME_liste_tickets_Remises.csv PIVOT_FIELD_NAME_LIST="Numéro du ticket de caisse magasin,Code Barre du produit,Description du produit" uv run python scripts/gdpr/merge_two_csv_files.py
```

#### Picard

Picard returns 1 spreadsheet containing multiple tables. We first need to store the Product table & the Tickets table in 2 seperate csv files.
```
FILEPATH_1=Picard_Produits.csv FILEPATH_2=Picard_Tickets.csv PIVOT_FIELD_NAME_LIST="NUMERO DE TICKET" EXCLUDE_FIELD_NAME_LIST="PRIX TTC" uv run python scripts/gdpr/merge_two_csv_files.py
```
