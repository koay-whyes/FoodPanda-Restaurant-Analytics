#!/usr/bin/env python
# coding: utf-8

# import libraries
import importlib
import subprocess
import sys
import pandas as pd
import numpy as np
import re
from pathlib import Path

pd.set_option("display.max_columns", 200)
pd.set_option("display.width", 140)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def camel_to_snake(name):
    """Convert camelCase to snake_case"""
    name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()


def find_csv_pairs():
    """Find all restaurant and review CSV pairs in archive folder"""
    archive_path = Path("./archive")
    restos_files = sorted(archive_path.glob("*_restos.csv"))
    
    pairs = []
    for resto_file in restos_files:
        # Extract the base name (e.g., "my_cyberjaya" from "my_cyberjaya_restos.csv")
        base_name = resto_file.stem.replace("_restos", "")
        
        # Find corresponding reviews file, including odd suffix variants like "_reviews.csv.zip.csv"
        review_candidates = sorted(archive_path.glob(f"{base_name}_reviews*.csv"))
        reviews_file = review_candidates[0] if review_candidates else None
        if reviews_file is not None:
            pairs.append({
                'base_name': base_name,
                'resto_file': resto_file,
                'reviews_file': reviews_file
            })
            print(f"Found pair: {base_name}")
        else:
            print(f"⚠ Warning: No reviews file for {base_name}")
    
    return pairs


def clean_reviewers_column(df):
    """Convert messy reviewers column to clean integers"""
    df = df.copy()
    before = df['reviewers'].nunique()

    def extract_number(val):
        if pd.isna(val):
            return np.nan
        val_str = str(val).strip()
        match = re.search(r'\((\d+)\+?\)', val_str)
        if match:
            return int(match.group(1))
        try:
            return int(float(val_str))
        except:
            return np.nan

    df['reviewers'] = df['reviewers'].apply(extract_number)

    after = df['reviewers'].nunique()
    nulls = df['reviewers'].isnull().sum()

    print(f"Reviewers column cleaning:")
    print(f"  Original unique values: {before}")
    print(f"  Clean unique values: {after}")
    print(f"  Converted to null: {nulls} ({nulls/len(df)*100:.1f}%)")

    return df


def strip_strings(df):
    """Ensure all strings are stripped of leading/trailing whitespace"""
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].str.strip()
    return df


def check_date_consistency(df, date_columns):
    """Check if dates are in consistent format"""
    inconsistent_dates = {}
    for col in date_columns:
        try:
            pd.to_datetime(df[col], errors='coerce')
        except Exception as e:
            inconsistent_dates[col] = str(e)
    return inconsistent_dates


def check_date_order(df, created_col, updated_col):
    """Ensure createdAt < updatedAt"""
    return df[df[created_col] > df[updated_col]]


def clean_city_data(resto_df, reviews_df, city_name):
    """Apply all cleaning transformations to a city's restaurant and review data"""
    
    print(f"\n{'='*80}")
    print(f"CLEANING: {city_name.upper()}")
    print(f"{'='*80}")
    
    # Step 1: Convert column names
    print(f"\nStep 1: Converting column names to snake_case...")
    resto_df.columns = [camel_to_snake(col) for col in resto_df.columns]
    reviews_df.columns = [camel_to_snake(col) for col in reviews_df.columns]
    
    # Step 2: Clean reviewers column
    print(f"Step 2: Cleaning reviewers column...")
    resto_df = clean_reviewers_column(resto_df)
    resto_df.rename(columns={'reviewers': 'review_count'}, inplace=True)
    
    # Step 3: Rename columns in reviews
    print(f"Step 3: Standardizing column names in reviews...")
    reviews_df.rename(columns={'text': 'customer_review'}, inplace=True)
    reviews_df.rename(columns={'overall': 'overall_rating'}, inplace=True)
    reviews_df.rename(columns={'restaurant_food': 'food_rating'}, inplace=True)
    reviews_df.rename(columns={'rider': 'delivery_rating'}, inplace=True)
    
    # Step 4: Convert datetime columns
    print(f"Step 4: Converting datetime columns...")
    for c in ["created_at", "updated_at"]:
        if c in reviews_df.columns:
            reviews_df[c] = pd.to_datetime(reviews_df[c], errors="coerce", utc=True)
    
    # Step 5: Convert rating columns to integers
    print(f"Step 5: Converting rating columns to integers...")
    for col in ['overall_rating', 'food_rating', 'delivery_rating']:
        if col in reviews_df.columns:
            reviews_df[col] = reviews_df[col].round()
            reviews_df[col] = reviews_df[col].astype(pd.Int64Dtype())
            reviews_df.loc[reviews_df[col] < 1, col] = pd.NA
            reviews_df.loc[reviews_df[col] > 5, col] = pd.NA
    
    # Step 6: Convert like_count to int
    print(f"Step 6: Converting like_count...")
    try:
        reviews_df['like_count'] = reviews_df['like_count'].astype(int)
        print(f"  ✓ Successfully converted like_count to int")
    except (ValueError, KeyError) as e:
        print(f"  ⚠ Could not convert like_count: {e}")
    
    # Step 7: Remove duplicates
    print(f"Step 7: Removing duplicates...")
    initial_rows = len(reviews_df)
    reviews_df.drop_duplicates(inplace=True)
    removed = initial_rows - len(reviews_df)
    print(f"  Removed {removed} duplicate rows from reviews table")
    
    # Step 8: Strip whitespace from strings
    print(f"Step 8: Stripping whitespace from strings...")
    resto_df = strip_strings(resto_df)
    reviews_df = strip_strings(reviews_df)
    
    # Step 9: Drop location column if exists
    print(f"Step 9: Cleaning columns...")
    if 'location' in resto_df.columns:
        resto_df.drop(columns=['location'], inplace=True)
    
    # Step 10: Fix [] placeholders in replies column
    print(f"Step 10: Cleaning replies column...")
    if 'replies' in reviews_df.columns:
        placeholder_replies = reviews_df[reviews_df['replies'].str.strip() == '[]']
        print(f"  Replacing {len(placeholder_replies)} [] placeholders with NaN")
        reviews_df.loc[
            reviews_df['replies'].str.strip() == '[]',
            'replies'
        ] = np.nan
    
    # Step 11: Fix invalid food_type values
    print(f"Step 11: Fixing invalid food_type values...")
    if 'food_type' in resto_df.columns:
        # Reclassify known ambiguous "international" stores
        name_norm = resto_df['complete_store_name'].fillna('').str.strip().str.lower()
        food_norm = resto_df['food_type'].fillna('').str.strip().str.lower()
        international_mask = food_norm == 'international'
        
        resto_df.loc[international_mask & (name_norm == 'aldar lounge'), 'food_type'] = 'Middle Eastern'
        resto_df.loc[international_mask & (name_norm == 'meet & greet cafe'), 'food_type'] = 'Western'
        
        # Replace invalid time-like food_type values with NaN
        invalid_count = len(resto_df[resto_df['food_type'].str.contains(r'\d+\s*min', case=False, na=False)])
        resto_df.loc[
            resto_df['food_type'].str.contains(r'\d+\s*min', case=False, na=False),
            'food_type'
        ] = np.nan
        print(f"  Replaced {invalid_count} time-like food_type values with NaN")
    
    print(f"\n✓ {city_name} cleaning complete!")
    print(f"  Restos: {len(resto_df)} rows, {len(resto_df.columns)} columns")
    print(f"  Reviews: {len(reviews_df)} rows, {len(reviews_df.columns)} columns")
    
    return resto_df, reviews_df



def print_validation_report(resto_df, reviews_df, city_name):
    """Print detailed validation report for cleaned data"""
    print(f"\n{'='*80}")
    print(f"VALIDATION REPORT: {city_name.upper()}")
    print(f"{'='*80}")
    
    print("\n--- RESTAURANTS DATA ---")
    print(f"Shape: {resto_df.shape}")
    print(f"Nulls:\n{resto_df.isnull().sum()}")
    
    if 'average_rating' in resto_df.columns:
        invalid_ratings = resto_df[
            (resto_df['average_rating'] < 1) | (resto_df['average_rating'] > 5)
        ]
        if len(invalid_ratings) > 0:
            print(f"❌ Found {len(invalid_ratings)} ratings outside 1-5 range")
        else:
            print(f"✓ All ratings are within 1-5 range: {resto_df['average_rating'].min():.2f} - {resto_df['average_rating'].max():.2f}")
    
    print("\n--- REVIEWS DATA ---")
    print(f"Shape: {reviews_df.shape}")
    print(f"Nulls:\n{reviews_df.isnull().sum()}")
    
    # Check rating columns
    for rating_col in ['overall_rating', 'food_rating', 'delivery_rating']:
        if rating_col in reviews_df.columns:
            non_null = reviews_df[rating_col].notna().sum()
            null_count = reviews_df[rating_col].isna().sum()
            if non_null > 0:
                min_val = reviews_df[rating_col].min()
                max_val = reviews_df[rating_col].max()
                print(f"✓ {rating_col}: {min_val} - {max_val} ({null_count} nulls)")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("Starting batch cleaning of all cities' restaurant data...")
    print("="*80)
    
    # Find all CSV pairs
    csv_pairs = find_csv_pairs()
    print(f"\nFound {len(csv_pairs)} city pairs to process\n")
    
    # Create cleaned output folder if it doesn't exist
    cleaned_path = Path("./cleaned")
    cleaned_path.mkdir(exist_ok=True)
    
    # Process each city
    successful_cities = []
    failed_cities = []
    
    for pair in csv_pairs:
        try:
            base_name = pair['base_name']
            city_name = base_name.replace('my_', '').replace('_', ' ')
            
            print(f"\n{'='*80}")
            print(f"Loading data for {city_name}...")
            print(f"{'='*80}")
            
            # Load data
            resto_df = pd.read_csv(pair['resto_file'])
            reviews_df = pd.read_csv(pair['reviews_file'])
            
            print(f"✓ Loaded {len(resto_df)} restaurants and {len(reviews_df)} reviews")
            
            # Clean data
            resto_df, reviews_df = clean_city_data(resto_df, reviews_df, city_name)
            
            # Validate
            print_validation_report(resto_df, reviews_df, city_name)
            
            # Save cleaned data
            resto_output = cleaned_path / f"cleaned_{base_name}_restos.csv"
            reviews_output = cleaned_path / f"cleaned_{base_name}_reviews.csv"
            
            resto_df.to_csv(resto_output, index=False)
            reviews_df.to_csv(reviews_output, index=False)
            
            print(f"\n✓ Saved cleaned data:")
            print(f"  - {resto_output.name}")
            print(f"  - {reviews_output.name}")
            
            successful_cities.append(city_name)
            
        except Exception as e:
            print(f"❌ Error processing {city_name}: {str(e)}")
            import traceback
            traceback.print_exc()
            failed_cities.append(city_name)
    
    # Final summary
    print(f"\n{'='*80}")
    print("BATCH CLEANING COMPLETE")
    print(f"{'='*80}")
    print(f"\n✓ Successfully cleaned: {len(successful_cities)} cities")
    for city in successful_cities:
        print(f"  - {city}")
    
    if failed_cities:
        print(f"\n❌ Failed to clean: {len(failed_cities)} cities")
        for city in failed_cities:
            print(f"  - {city}")
    
    print(f"\nAll cleaned files saved to: {cleaned_path.absolute()}")


