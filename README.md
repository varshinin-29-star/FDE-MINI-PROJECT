# Public Transportation Data Analysis
TEAM MEMBERS : N.VARSHINI,v.PRAHARSHA

FDE Mini Project 21 — an end-to-end passenger-load analysis using the supplied transport dataset.

## GitHub repository and dashboard access

Project source: <https://github.com/varshinin-29-star/FDE-MINI-PROJECT>.

The local dashboard address, `http://127.0.0.1:5000`, works only on the computer running Flask. This repository does not yet have a public live dashboard; deploy the Flask app to a hosting provider if you need a shareable website URL.

## What is included

- `clean_data.py` — validates, cleans, deduplicates, imputes, flags passenger outliers, and builds a SQLite database containing the cleaned observations and dashboard summaries.
- `app.py`, `templates/`, `static/` — Flask web dashboard with date, line and stop filters, searchable rankings, filtered CSV export, interactive charts, and responsive themes.
- `build_charts.py` — five Matplotlib figures used by the dashboard and slides.
- `sql/insights.sql` — six meaningful SQLite analysis queries.
- `run_insights.py` — executes each SQL query and prints its results.
- `make_slides.py` — creates the project presentation, including a practical peak-hour example and two credited CC BY 2.0 transit photos in `static/photos/`.
- `public_transport.parquet` — supplied source dataset (included in the source ZIP).

The generated `transport.db` is intentionally excluded from the source ZIP because it is built from the included Parquet data and is much larger than the code. Run preprocessing to regenerate it.

## Setup on Windows

Open PowerShell in this project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python clean_data.py
python build_charts.py
python run_insights.py
python make_slides.py
python app.py
```

Open <http://127.0.0.1:5000> to view the dashboard. The dashboard JSON API is at <http://127.0.0.1:5000/api/summary>. For local demonstration, keep the Flask process running; public deployment requires a hosting provider and an uploaded database.

Use the dashboard filter form to compare a date range, line, and/or stop. **Download CSV** exports the current selection's summary, month/hour trends, rankings, and direction results. Search boxes narrow the visible line and stop rankings.

## Public deployment on Render

The project now includes `render.yaml` for a paid Render web service with a 5 GB persistent disk mounted at `/var/data`. Render's persistent disk is only available to the running service, not during the build step, so the existing SQLite database must be copied to the disk after the first deploy.

1. Connect the existing repository, <https://github.com/varshinin-29-star/FDE-MINI-PROJECT>, to Render. The Parquet file and generated CSV/database are excluded from GitHub by `.gitignore`; the source ZIP includes the Parquet dataset.
2. In Render, choose **New → Blueprint**, connect that repository, and approve the `transit-insights` service. The service needs a paid plan that supports persistent disks; review the disk size and cost in Render before creating it.
3. After the first deploy, use Render's SSH details and Windows `scp` to copy the local `transport.db` to `/var/data/transport.db` on the service. The command format is `scp -s .\\transport.db YOUR_SERVICE@ssh.YOUR_REGION.render.com:/var/data/transport.db`; replace the SSH destination with the value shown for your service. Keep the disk mounted at `/var/data`; the app will return a clear 503 until the database is copied.
4. Open the `https://<your-service>.onrender.com` address shown by Render. Check the home page and `/api/summary`.

The Render URL is created by Render after you deploy; it cannot be generated from this workspace. Do not share your hosting credentials. The app binds to Render's `PORT`, uses `DATABASE_PATH` for the persistent SQLite file, and exposes `/healthz` for service health checks.

Create a source ZIP (including the provided Parquet data and generated figures):

```powershell
python package_project.py
```

## Cleaning and analysis notes

- The input contains 19 source fields. `operating_day` is parsed into a date/time and an ISO operating-date field; `operating_hour` is derived from departure seconds, including trips after midnight.
- Exact duplicate rows are removed. Infinite values are changed to missing values. Missing numeric values are median-imputed; zero/negative seat capacities and negative passenger counts are treated as invalid before imputation.
- Passenger-load outliers are flagged using the Tukey upper fence (`Q3 + 1.5 × IQR`) and retained. Observations above recorded vehicle seats are separately flagged as capacity exceedances, not discarded.
- The source has no text categories requiring one-hot encoding: line, stop and direction are already numeric identifiers. Direction IDs are presented as “Direction 1/2”; no unsupported geographic names are inferred.
- Load factor is passengers divided by recorded vehicle seats. The dashboard describes records as **stop-level passenger observations**, not unique people or unique trips.
- Line and stop rankings exclude groups with fewer than 1,000 observations to reduce small-sample effects.

## Dataset and initial findings

The supplied Parquet file has 21,106,698 rows and 19 columns, covers 2020-03-04 through 2023-05-31 across 652 operating dates, and initially contains 287,752 exact duplicate rows. `stop_position` and `vehicle_seats` contain 6,518 and 3,162 missing values respectively; zero-capacity values are also treated as invalid. After duplicate removal, preprocessing imputed 10,137 missing/invalid numeric values, flagged 759,333 passenger outliers, and flagged 82,527 observations above recorded seat capacity. Final counts and outlier thresholds are stored in the `project_metadata` table.

The executed SQL results show the largest average stop-level passenger counts around 15:00–16:00. Among lines with at least 1,000 observations, line 79 has the highest average (27.67); among stops with at least 1,000 observations, stop 367 has the highest average (38.87). These are IDs only—the source does not include verified names or locations.

## Team submission reminders


