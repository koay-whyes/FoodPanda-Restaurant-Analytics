# Malaysian FoodPanda Restaurant Analytics

A comprehensive analysis of FoodPanda restaurant performance and customer reviews across major Malaysian cities, with sentiment analysis and interactive visualizations.

## Project Overview

This project analyzes restaurant performance data from FoodPanda across 9 major Malaysian cities:
- Cyberjaya, Johor Bahru, Kajang, Klang, Kuala Lumpur, Petaling Jaya, Puchong, Putrajaya, and Shah Alam

The analysis provides insights into:
- **Restaurant performance metrics** (ratings, review counts, food types)
- **Customer sentiment** (NLP-based sentiment scoring across 10,000+ reviews)
- **Geographic patterns** (restaurant distribution and ratings by location)
- **Temporal trends** (how ratings and reviews change over time)

## Data & Methodology

### Data Sources
- **Restaurants:** 3,000+ unique restaurants with details on cuisine type, ratings, and location
- **Reviews:** 10,000+ customer reviews with ratings for overall experience, food quality, and delivery
- **Data Collection:** Dataset downloaded from Kaggle: [Malaysian Cities Food Panda Resto Reviews](https://www.kaggle.com/datasets/bwandowando/malaysian-cities-food-panda-resto-reviews/)

### Data Processing Pipeline
1. **Cleaning:** Standardized column names, handled inconsistent data formats, validated rating ranges (1-5)
2. **Aggregation:** Merged city-specific datasets into master datasets for analysis
3. **Enrichment:** 
   - Sentiment analysis using VADER (rule-based NLP) on review text
   - Optional geocoding for map-based visualizations
4. **Validation:** Checked for data consistency and outliers

### Key Datasets
- `master_restos.csv` — 3,000+ restaurants with aggregated metrics
- `master_reviews.csv` — 10,000+ reviews with standardized ratings
- `master_reviews_sentiment.csv` — Reviews with sentiment scores (-1 to +1)

## Dashboard & Visualizations

**Tableau Dashboard:** `Malaysia Restaurant Performance Dashboard.twb`

Interactive dashboard featuring:
- **KPIs:** Average ratings, total reviews, restaurant count by city
- **Distribution Analysis:** Rating and review count histograms across cities
- **Time Trends:** How customer satisfaction and engagement evolved
- **Top Performers:** Highest-rated restaurants and most-reviewed establishments
- **Geographic Map:** Restaurants plotted by location with performance overlay

## Technical Stack

- **Languages:** Python 3
- **Data Processing:** pandas, NumPy
- **NLP:** VADER Sentiment Analysis
- **Visualization:** Tableau Desktop, matplotlib, seaborn
- **Geocoding:** Nominatim (OpenStreetMap) / Google Maps API

## Repository Structure

```
├── master_restos.csv                              # Aggregated restaurant dataset
├── master_reviews.csv                             # Aggregated reviews dataset
├── master_reviews_sentiment.csv                   # Reviews with sentiment scores
├── Malaysia Restaurant Performance Dashboard.twb  # Interactive dashboard
├── scripts/
│   ├── merge_cleaned_restos.py                   # Consolidates restaurant data
│   ├── merge_cleaned_reviews.py                  # Consolidates review data
│   └── add_sentiment_and_geocode.py              # Sentiment & geocoding pipeline
├── cleaned/                                       # City-specific cleaned datasets
└── archive/                                       # Raw data extracts by city
```

## Key Insights

- Sentiment analysis reveals consistent patterns in customer satisfaction across cities
- Geographic clustering shows restaurant density varies significantly by city
- Food type and delivery speed strongly correlate with review sentiment
- Time series analysis shows seasonal trends in customer engagement

## Skills & Technologies Demonstrated

✅ **Data Engineering:** Data validation, CSV aggregation  
✅ **Data Analysis:** Exploratory data analysis, statistical summarization  
✅ **NLP:** VADER sentiment analysis, text processing  
✅ **Business Intelligence:** Tableau dashboard design, KPI tracking  

## Project Outcomes

- Processed 10,000+ reviews with sentiment analysis
- Created interactive Tableau dashboard for stakeholder reporting
- Identified key performance indicators for restaurant benchmarking
- Demonstrated ability to work with real-world messy data

## Notes

- Sentiment analysis uses VADER (fast, rule-based) rather than deep learning for reproducibility and speed
- All datasets are anonymized with no personally identifiable information
- For Tableau dashboard to function, ensure `master_restos.csv` and `master_reviews_sentiment.csv` are in the same directory as the `.twb` file
