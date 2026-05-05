**Overview**: This repo contains cleaned FoodPanda restaurant and review CSVs for several Malaysian cities. Use `master_restos.csv` and `master_reviews.csv` as Tableau data sources.

**Scripts**:
- **`scripts/merge_cleaned_restos.py`**: Consolidates cleaned restaurant CSVs into `master_restos.csv`.
- **`scripts/merge_cleaned_reviews.py`**: Concatenates cleaned review CSVs into `master_reviews.csv`.
- **`scripts/add_sentiment_and_geocode.py`**: Optional augmentation script.
  - Sentiment: adds `sentiment_score` to reviews using VADER (rule-based).
  - Geocode: adds `latitude` and `longitude` to restaurants using Nominatim or Google.

**Install dependencies (recommended virtualenv)**
```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Run sentiment (example)**
```bash
python scripts/add_sentiment_and_geocode.py --sentiment --input master_reviews.csv --output master_reviews_sentiment.csv
```

**Run geocoding (Nominatim, polite rate-limit)**
```bash
python scripts/add_sentiment_and_geocode.py --geocode --input master_restos.csv --output master_restos_geocoded.csv --provider nominatim
```

**If you have a Google Maps API key**
```bash
python scripts/add_sentiment_and_geocode.py --geocode --provider google --key YOUR_KEY --input master_restos.csv --output master_restos_geocoded.csv
```

**Tableau quick connect**:
- Open Tableau Desktop → Connect → Text file → select `master_restos.csv` or `master_reviews.csv`.
- To combine both datasets: use the Data Source canvas and create a relationship on `store_id`.
- Create an Extract (Data → Extract) for performance and save as `.hyper`.
- Recommended sheets: KPIs, Ratings distribution, Time trend, Top restaurants, Map (set geographic role on `latitude`/`longitude`).

**Notes & best practices**:
- The sentiment step uses VADER (no ML model training). It’s deterministic and fast.
- Nominatim has strict rate limits; avoid bulk geocoding in short bursts. Consider paid APIs for large volumes.
- Back up `master_*.csv` before running augmentation scripts.

