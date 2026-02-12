# VilleIdeal Cloud Function (GCP)

HTTP Cloud Function that scrapes city KPI scores from VilleIdeal, writes per-city CSV files to Google Cloud Storage, and orchestrates large department runs via Cloud Tasks.

![Architecture](<Architecture Documentation - Web scraping Architecture cities analytisc.png>)

## What this service does

The function supports two modes:

1. Department mode (fan-out):
- Input contains only `department`.
- Reads `gs://.../departments/<department>.csv`.
- Enqueues one Cloud Task per city (1-hour delay between tasks).

2. City mode (scrape + write):
- Input contains `department`, `city`, and `city_url`.
- Scrapes KPI scores from `city_url`.
- Writes `gs://.../cities/<department>_<city>.csv`.

## Request payload

### Department mode

```json
{
  "department": "yvelines"
}
```

### City mode

```json
{
  "department": "yvelines",
  "city": "Versailles",
  "city_url": "https://www.ville-ideale.fr/versailles_78646"
}
```

## Required environment variables

The function expects these variables:

- `BUCKET_PATH`: GCS URI root (example: `gs://villeideal`)
- `QUEUE_NAME`: Cloud Tasks queue name
- `LOCATION`: GCP region for the queue (example: `europe-west1`)
- `DEP_PROJECT`: GCP project ID hosting Cloud Tasks
- `CF_URL`: public URL of this function (used by Cloud Tasks callback)
- `TASK_CF_INVOKER`: service account email used in OIDC token for task HTTP calls

## Input data contract

For department mode, the CSV file at:

- `gs://<bucket>/departments/<department>.csv`

must contain at least:

- `city` (city name)
- `link` (VilleIdeal city page URL)

## Output files

For each scraped city, one CSV is written to:

- `gs://<bucket>/cities/<department>_<city>.csv`

The output is pivoted to one row per city with KPI columns:

- `Environnement`
- `Transports`
- `Sécurité`
- `Santé`
- `Sports et loisirs`
- `Culture`
- `Enseignement`
- `Commerces`
- `Qualité de vie`

## Project structure

```text
services/villeideal/src/main.py          # Cloud Function entrypoint
services/villeideal/src/task_manager.py  # Cloud Tasks creation helper
services/villeideal/src/requirements.txt # Python dependencies
```

## Local execution (quick check)

From `services/villeideal/src`, install dependencies and run:

```bash
pip install -r requirements.txt
python main.py
```

Notes:
- `main.py` includes a local `__main__` block with sample environment values and a mock Flask request.
- Local runs that access `gs://...` require valid Google credentials and bucket access.

## Deploying to Google Cloud Functions

Example command (adapt to your project/region/runtime):

```bash
gcloud functions deploy villeideal_scraping \
  --gen2 \
  --runtime=python311 \
  --region=europe-west1 \
  --source=services/villeideal/src \
  --entry-point=main \
  --trigger-http \
  --set-env-vars=BUCKET_PATH=gs://villeideal,QUEUE_NAME=villeideal-scraping-queue,LOCATION=europe-west1,DEP_PROJECT=<PROJECT_ID>,CF_URL=<FUNCTION_URL>,TASK_CF_INVOKER=<SERVICE_ACCOUNT_EMAIL>
```

## Cloud Tasks behavior

- Task names are generated with department, normalized city name, and timestamp.
- Each city task is delayed by `index * 3600` seconds (1 hour spacing).
- Tasks call the same Cloud Function URL using OIDC authentication.

## Operations and troubleshooting

- Ensure the invoker service account in `TASK_CF_INVOKER` has permission to call the function.
- Ensure runtime identity has:
  - read/write access to GCS bucket paths used in `BUCKET_PATH`
  - permission to create tasks in the configured queue
- If no KPIs are written, verify the VilleIdeal HTML structure still exposes KPI rows in table `tr` with `th/td`.
