"""Add sentiment scores to reviews and optional geocode restaurants.

Usage examples:
  # sentiment only
  python scripts/add_sentiment_and_geocode.py --sentiment --input master_reviews.csv --output master_reviews_sentiment.csv

  # geocode restos with Nominatim (no API key, rate-limited)
  python scripts/add_sentiment_and_geocode.py --geocode --input master_restos.csv --output master_restos_geocoded.csv --provider nominatim

Notes:
  - Sentiment uses VADER (rule-based). Install with `pip install vaderSentiment`.
  - Geocoding supports 'nominatim' (no key) or 'google' (requires API key via --key).
  - Script works with pandas if available, else falls back to csv module.
"""

import argparse
import csv
import time
from pathlib import Path

try:
    import pandas as pd
except Exception:
    pd = None

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
except Exception:
    SentimentIntensityAnalyzer = None

import requests


def compute_sentiment_csv(input_path: Path, output_path: Path, text_field: str = 'review_text'):
    if SentimentIntensityAnalyzer is None:
        print('vaderSentiment not installed. Install with: pip install vaderSentiment')
        return
    analyzer = SentimentIntensityAnalyzer()

    if pd is not None:
        df = pd.read_csv(input_path, dtype=str)
        if text_field not in df.columns:
            print(f"Text field '{text_field}' not found in {input_path}")
            return
        scores = df[text_field].fillna('').astype(str).apply(lambda t: analyzer.polarity_scores(t)['compound'])
        df['sentiment_score'] = scores
        df.to_csv(output_path, index=False)
        print('Wrote', output_path)
        return

    # fallback CSV stream
    with input_path.open(newline='', encoding='utf-8') as inf, output_path.open('w', newline='', encoding='utf-8') as outf:
        reader = csv.DictReader(inf)
        fieldnames = list(reader.fieldnames or [])
        if text_field not in fieldnames:
            print(f"Text field '{text_field}' not found in {input_path}")
            return
        if 'sentiment_score' not in fieldnames:
            fieldnames.append('sentiment_score')
        writer = csv.DictWriter(outf, fieldnames=fieldnames)
        writer.writeheader()
        for r in reader:
            text = (r.get(text_field) or '')
            r['sentiment_score'] = analyzer.polarity_scores(text)['compound']
            writer.writerow(r)
    print('Wrote', output_path)


def geocode_nominatim(address):
    url = 'https://nominatim.openstreetmap.org/search'
    params = {'q': address, 'format': 'json', 'limit': 1}
    headers = {'User-Agent': 'malaysian-restos-geocoder/1.0 (+https://example)'}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        r.raise_for_status()
        results = r.json()
        if results:
            return results[0].get('lat'), results[0].get('lon')
    except Exception as e:
        print('Nominatim error for:', address[:60], '...', e)
    return None, None


def geocode_google(address, api_key):
    url = 'https://maps.googleapis.com/maps/api/geocode/json'
    params = {'address': address, 'key': api_key}
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        resp = r.json()
        if resp.get('results'):
            loc = resp['results'][0]['geometry']['location']
            return loc.get('lat'), loc.get('lng')
    except Exception as e:
        print('Google geocode error for:', address[:60], '...', e)
    return None, None


def geocode_restos(input_path: Path, output_path: Path, provider='nominatim', api_key=None, address_field='location'):
    if pd is not None:
        df = pd.read_csv(input_path, dtype=str)
        if address_field not in df.columns:
            print(f"Address field '{address_field}' not found in {input_path}")
            return
        lat_col = 'latitude'
        lon_col = 'longitude'
        if lat_col in df.columns and lon_col in df.columns:
            print('Latitude/longitude already present; writing copy with same columns.')
            df.to_csv(output_path, index=False)
            print('Wrote', output_path)
            return

        lats = []
        lons = []
        for addr in df[address_field].fillna('').astype(str):
            if not addr.strip():
                lats.append('')
                lons.append('')
                continue
            if provider == 'nominatim':
                lat, lon = geocode_nominatim(addr)
                time.sleep(1)  # polite delay
            else:
                lat, lon = geocode_google(addr, api_key)
                time.sleep(0.1)
            lats.append(lat or '')
            lons.append(lon or '')
        df[lat_col] = lats
        df[lon_col] = lons
        df.to_csv(output_path, index=False)
        print('Wrote', output_path)
        return

    # fallback CSV streaming (slower)
    with input_path.open(newline='', encoding='utf-8') as inf, output_path.open('w', newline='', encoding='utf-8') as outf:
        reader = csv.DictReader(inf)
        fieldnames = list(reader.fieldnames or [])
        if address_field not in fieldnames:
            print(f"Address field '{address_field}' not found in {input_path}")
            return
        if 'latitude' not in fieldnames:
            fieldnames.append('latitude')
        if 'longitude' not in fieldnames:
            fieldnames.append('longitude')
        writer = csv.DictWriter(outf, fieldnames=fieldnames)
        writer.writeheader()
        for r in reader:
            addr = (r.get(address_field) or '')
            if not addr.strip():
                r['latitude'] = ''
                r['longitude'] = ''
            else:
                if provider == 'nominatim':
                    lat, lon = geocode_nominatim(addr)
                    time.sleep(1)
                else:
                    lat, lon = geocode_google(addr, api_key)
                    time.sleep(0.1)
                r['latitude'] = lat or ''
                r['longitude'] = lon or ''
            writer.writerow(r)
    print('Wrote', output_path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--sentiment', action='store_true', help='Add sentiment_score to reviews')
    p.add_argument('--geocode', action='store_true', help='Geocode restaurants')
    p.add_argument('--input', '-i', required=True, help='Input CSV path')
    p.add_argument('--output', '-o', required=True, help='Output CSV path')
    p.add_argument('--provider', choices=['nominatim', 'google'], default='nominatim')
    p.add_argument('--key', help='API key for provider (google)')
    p.add_argument('--text-field', default='review_text', help='Text field name for sentiment (default: review_text)')
    args = p.parse_args()

    inp = Path(args.input)
    out = Path(args.output)
    if args.sentiment:
        compute_sentiment_csv(inp, out, text_field=args.text_field)
    elif args.geocode:
        geocode_restos(inp, out, provider=args.provider, api_key=args.key)
    else:
        print('No operation selected. Use --sentiment or --geocode')


if __name__ == '__main__':
    main()
