#!/usr/bin/env python
# coding: utf-8

# In[1]:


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


# In[2]:


# load datasets
cyber_restos_df = pd.read_csv("./archive/my_cyberjaya_restos.csv")
cyber_restos_df.head()


# In[3]:


cyber_reviews_df = pd.read_csv("./archive/my_cyberjaya_reviews.csv")
# cyber_reviews_df.head()


# In[4]:


# check column names
def camel_to_snake(name):
    name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()

cyber_restos_df.columns = [camel_to_snake(col) for col in cyber_restos_df.columns]
cyber_reviews_df.columns = [camel_to_snake(col) for col in cyber_reviews_df.columns]


# In[5]:


# check data types
cyber_restos_df.dtypes


# In[6]:


# reviewers 
def clean_reviewers_column(df):
    """Convert messy reviewers column to clean integers"""

    # Make a copy to avoid warnings
    df = df.copy()

    # (500+) → 500 (take the number, drop parentheses and plus)
    # (1000+) → 1000

    # Step 1: Extract numbers from parentheses patterns

    before = df['reviewers'].nunique()

    def extract_number(val):
        if pd.isna(val):
            return np.nan

        val_str = str(val).strip()

        # Handle (500+) pattern - extract the number
        match = re.search(r'\((\d+)\+?\)', val_str)
        if match:
            return int(match.group(1))

        # Handle plain numbers
        try:
            return int(float(val_str))
        except:
            return np.nan

    df['reviewers'] = df['reviewers'].apply(extract_number)

    # Report what happened
    after = df['reviewers'].nunique()
    nulls = df['reviewers'].isnull().sum()

    print(f"Reviewers column cleaning:")
    print(f"  Original unique values: {before}")
    print(f"  Clean unique values: {after}")
    print(f"  Converted to null: {nulls} ({nulls/len(df)*100:.1f}%)")

    return df

# Apply to stores table
cyber_restos_df = clean_reviewers_column(cyber_restos_df)

cyber_restos_df.rename(columns={'reviewers': 'review_count'}, inplace=True)
cyber_restos_df.tail()


# In[7]:


cyber_restos_df.dtypes


# In[8]:


cyber_reviews_df.dtypes


# In[9]:


# Datetime columns
for c in ["created_at", "updated_at"]:
    if c in cyber_reviews_df.columns:
        cyber_reviews_df[c] = pd.to_datetime(cyber_reviews_df[c], errors="coerce", utc=True)

cyber_reviews_df.rename(columns={'text': 'customer_review'}, inplace=True)
cyber_reviews_df.rename(columns={'overall': 'overall_rating'}, inplace=True)
cyber_reviews_df.rename(columns={'restaurant_food': 'food_rating'}, inplace=True)
cyber_reviews_df.rename(columns={'rider': 'delivery_rating'}, inplace=True)


# In[10]:


# For rating columns (overall_rating, food_rating, delivery_rating):

# Do this:
for col in ['overall_rating', 'food_rating', 'delivery_rating']:
    # Step 1: Round (in case of floating point errors like 4.9999999)
    cyber_reviews_df[col] = cyber_reviews_df[col].round()

    # Step 2: Convert to nullable integer
    cyber_reviews_df[col] = cyber_reviews_df[col].astype(pd.Int64Dtype())

    # Step 3: Verify range
    cyber_reviews_df.loc[cyber_reviews_df[col] < 1, col] = pd.NA
    cyber_reviews_df.loc[cyber_reviews_df[col] > 5, col] = pd.NA

print("✓ Ratings converted to integers (1-5)")
print(cyber_reviews_df[['overall_rating', 'food_rating', 'delivery_rating']].dtypes)


# In[11]:


try:
    cyber_reviews_df['like_count'] = cyber_reviews_df['like_count'].astype(int)
    cyber_reviews_df['delivery_rating'] = cyber_reviews_df['delivery_rating'].astype(pd.Int64Dtype())
    print("✓ Successfully converted to int")
except ValueError as e:
    print(f"❌ Cannot convert: {e}")


# In[12]:


cyber_reviews_df.head()


# In[13]:


cyber_reviews_df.dtypes


# In[14]:


# check for nulls
print(cyber_restos_df.isnull().sum())
print(cyber_restos_df.shape)
print(cyber_reviews_df.isnull().sum())
print(cyber_reviews_df.shape)


# In[15]:


cyber_restos_df.drop(columns=['location'], inplace=True)


# In[16]:


# remove duplicates (there is no exact duplicates in this dataset)
initial_rows = len(cyber_reviews_df)
cyber_reviews_df.drop_duplicates(inplace=True)
removed = initial_rows - len(cyber_reviews_df)
print(f"Removed {removed} duplicate rows from reviews table")


# In[17]:


cyber_restos_df.head()


# In[18]:


cyber_restos_df.describe()


# In[19]:


# Check for invalid values, consistency, and other issues in cyber_restos_df and cyber_reviews_df
import pandas as pd

# 2. Check if dates are in consistent format
def check_date_consistency(df, date_columns):
    inconsistent_dates = {}
    for col in date_columns:
        try:
            pd.to_datetime(df[col], errors='coerce')
        except Exception as e:
            inconsistent_dates[col] = str(e)
    return inconsistent_dates

# 3. Ensure all strings are stripped of leading/trailing whitespace
def strip_strings(df):
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].str.strip()
    return df

# 4. Verify categorical values are consistent
def check_categorical_consistency(df, categorical_columns):
    categorical_values = {}
    for col in categorical_columns:
        categorical_values[col] = df[col].unique()
    return categorical_values

# 5. Ensure createdAt < updatedAt
def check_date_order(df, created_col, updated_col):
    invalid_order = df[df[created_col] > df[updated_col]]
    return invalid_order

# Apply checks to cyber_restos_df
cyber_restos_df = strip_strings(cyber_restos_df)
# categorical_consistency_restos = check_categorical_consistency(cyber_restos_df, ['category'])

# Apply checks to cyber_reviews_df
date_consistency_reviews = check_date_consistency(cyber_reviews_df, ['created_at', 'updated_at'])
cyber_reviews_df = strip_strings(cyber_reviews_df)
# categorical_consistency_reviews = check_categorical_consistency(cyber_reviews_df, ['review_category'])
invalid_date_order_reviews = check_date_order(cyber_reviews_df, 'created_at', 'updated_at')

# Print results
# print("Categorical consistency in cyber_restos_df:", categorical_consistency_restos)
print("Date consistency issues in cyber_reviews_df:", date_consistency_reviews)
# print("Categorical consistency in cyber_reviews_df:", categorical_consistency_reviews)
print("Invalid date order in cyber_reviews_df:", invalid_date_order_reviews)


# In[20]:


# DATA VALIDATION CHECKS


# 1. Check food_type column for invalid values (should not contain time-like strings)
print("\n1. FOOD_TYPE VALIDATION:")
invalid_food_types = cyber_restos_df[
    cyber_restos_df['food_type'].str.contains(r'\d+\s*min', case=False, na=False)
]
if len(invalid_food_types) > 0:
    print(f"   ❌ Found {len(invalid_food_types)} invalid food_type values:")
    print(invalid_food_types[['store_id', 'food_type']].to_string())
else:
    print("   ✓ All food_type values are valid")

# 2. Check average_rating (should be between 1-5)
print("\n2. AVERAGE_RATING VALIDATION:")
invalid_ratings = cyber_restos_df[
    (cyber_restos_df['average_rating'] < 1) | (cyber_restos_df['average_rating'] > 5)
]
if len(invalid_ratings) > 0:
    print(f"   ❌ Found {len(invalid_ratings)} ratings outside 1-5 range:")
    print(invalid_ratings[['store_id', 'average_rating']].to_string())
else:
    print("   ✓ All ratings are within 1-5 range")
    print(f"   Range: {cyber_restos_df['average_rating'].min():.2f} - {cyber_restos_df['average_rating'].max():.2f}")



# 4. Check for unstripped strings
print("\n4. STRING STRIPPING CHECK:")
for col in cyber_restos_df.select_dtypes(include=['object']).columns:
    unstripped = cyber_restos_df[cyber_restos_df[col].str.len() != cyber_restos_df[col].str.strip().str.len()]
    if len(unstripped) > 0:
        print(f"   ❌ {col}: Found {len(unstripped)} unstripped strings")
    else:
        print(f"   ✓ {col}: All strings are stripped")

print("\n" + "="*80)
print("CYBER_REVIEWS_DF VALIDATION")
print("="*80)

# 1. Check replies column for empty strings and [] placeholders
print("\n1. REPLIES COLUMN VALIDATION:")
empty_replies = cyber_reviews_df[cyber_reviews_df['replies'].isna()]
placeholder_replies = cyber_reviews_df[cyber_reviews_df['replies'].str.strip() == '[]']
print(f"   - Empty/null replies: {len(empty_replies)}")
print(f"   - [] placeholder replies: {len(placeholder_replies)}")
print(f"   - Total records with empty replies: {len(empty_replies) + len(placeholder_replies)}")

# Sample of [] values
if len(placeholder_replies) > 0:
    print("   Sample of [] placeholders:")
    print(placeholder_replies[['uuid', 'replies']].head().to_string())

# 2. Check rating columns (overall_rating, food_rating, delivery_rating) are within 1-5
print("\n2. RATING COLUMNS VALIDATION:")
for rating_col in ['overall_rating', 'food_rating', 'delivery_rating']:
    invalid_ratings = cyber_reviews_df[
        (cyber_reviews_df[rating_col] < 1) | (cyber_reviews_df[rating_col] > 5)
    ]
    if len(invalid_ratings) > 0:
        print(f"   ❌ {rating_col}: Found {len(invalid_ratings)} ratings outside 1-5 range")
        print(f"      Min: {cyber_reviews_df[rating_col].min()}, Max: {cyber_reviews_df[rating_col].max()}")
    else:
        print(f"   ✓ {rating_col}: All ratings are within 1-5 range")
        print(f"      Range: {cyber_reviews_df[rating_col].min()} - {cyber_reviews_df[rating_col].max()}")

# 3. Check createdAt < updatedAt
print("\n3. DATE ORDER VALIDATION (created_at < updated_at):")
invalid_dates = cyber_reviews_df[cyber_reviews_df['created_at'] > cyber_reviews_df['updated_at']]
if len(invalid_dates) > 0:
    print(f"   ❌ Found {len(invalid_dates)} records where created_at > updated_at")
    print(invalid_dates[['uuid', 'created_at', 'updated_at']].head().to_string())
else:
    print("   ✓ All created_at dates are before updated_at dates")



# 5. Check for unstripped strings
print("\n5. STRING STRIPPING CHECK:")
for col in cyber_reviews_df.select_dtypes(include=['object']).columns:
    unstripped = cyber_reviews_df[cyber_reviews_df[col].str.len() != cyber_reviews_df[col].str.strip().str.len()]
    if len(unstripped) > 0:
        print(f"   ❌ {col}: Found {len(unstripped)} unstripped strings")
    else:
        print(f"   ✓ {col}: All strings are stripped")


# In[21]:


# FIX ISSUE 1: Invalid food_type values in cyber_restos_df
print("FIX 1: Cleaning invalid food_type values")
print("-" * 80)

# Step 1: Reclassify known ambiguous "international" stores
name_norm = cyber_restos_df['complete_store_name'].fillna('').str.strip().str.lower()
food_norm = cyber_restos_df['food_type'].fillna('').str.strip().str.lower()
international_mask = food_norm == 'international'

print("\nStep 1 - Reclassifying specific 'international' stores:")
print(cyber_restos_df.loc[international_mask, ['store_id', 'complete_store_name', 'food_type']].to_string(index=False))

cyber_restos_df.loc[international_mask & (name_norm == 'aldar lounge'), 'food_type'] = 'Middle Eastern'
cyber_restos_df.loc[international_mask & (name_norm == 'meet & greet cafe'), 'food_type'] = 'Western'

# Step 2: Show current invalid time-like values in food_type
invalid_food_types = cyber_restos_df[
    cyber_restos_df['food_type'].str.contains(r'\d+\s*min', case=False, na=False)
]
print(f"\nStep 2 - Before time-like cleanup: {len(invalid_food_types)} invalid values")
if len(invalid_food_types) > 0:
    print(invalid_food_types[['store_id', 'complete_store_name', 'food_type']].to_string(index=False))

# Step 3: Replace invalid time-like food_type values with NaN
cyber_restos_df.loc[
    cyber_restos_df['food_type'].str.contains(r'\d+\s*min', case=False, na=False),
    'food_type'
] = np.nan

remaining_international = cyber_restos_df[
    cyber_restos_df['food_type'].fillna('').str.strip().str.lower() == 'international'
]

print(f"\nAfter cleanup: {cyber_restos_df['food_type'].isna().sum()} null values in food_type")
print(f"Remaining 'international' rows: {len(remaining_international)}")
if len(remaining_international) > 0:
    print(remaining_international[['store_id', 'complete_store_name', 'food_type']].to_string(index=False))

print("\n✓ Updated mappings:")
print("  - Aldar Lounge -> Middle Eastern")
print("  - Meet & Greet Cafe -> Western")
print(cyber_restos_df[['store_id', 'complete_store_name', 'food_type']].isnull().sum())


# In[22]:


# FIX ISSUE 2: Replace [] placeholders with NaN in replies column
print("FIX 2: Cleaning [] placeholders in replies column")
print("-" * 80)

# Show current state
placeholder_replies = cyber_reviews_df[cyber_reviews_df['replies'].str.strip() == '[]']
print(f"\nBefore: {len(placeholder_replies)} records with [] placeholder")
print(f"Sample:")
print(placeholder_replies[['uuid', 'replies']].head().to_string())

# Replace [] with NaN (empty)
cyber_reviews_df.loc[
    cyber_reviews_df['replies'].str.strip() == '[]',
    'replies'
] = np.nan

# Also check if there are any completely empty strings
empty_replies = cyber_reviews_df[cyber_reviews_df['replies'].isna()]
print(f"\nAfter: {len(empty_replies)} null/empty replies")
print("\n✓ [] placeholders have been replaced with NaN")


# In[23]:


# FIX ISSUE 3: Handle null values in delivery_rating
print("FIX 3: Analyzing null values in delivery_rating")
print("-" * 80)

# Show nulls in delivery_rating
delivery_nulls = cyber_reviews_df[cyber_reviews_df['delivery_rating'].isna()]
print(f"\nNull delivery_rating values: {len(delivery_nulls)} out of {len(cyber_reviews_df)} records")
print(f"Percentage: {len(delivery_nulls)/len(cyber_reviews_df)*100:.2f}%")

# Check if there's a pattern - do these reviews have anything different?
print("\nChecking records with null delivery_rating:")
print(delivery_nulls[['uuid', 'overall_rating', 'food_rating', 'delivery_rating']].head(10).to_string())

# Check what the distribution of delivery_rating is for non-null values
print("\nDelivery rating distribution (non-null values):")
print(cyber_reviews_df['delivery_rating'].value_counts().sort_index())

print("\nOptions for handling delivery_rating nulls:")
print("1. Keep as NaN (most accurate - customer didn't rate delivery)")
print("2. Fill with overall_rating (assume delivery experience matches overall rating)")
print("3. Fill with mode/median of delivery_rating")
print("4. Delete rows with null delivery_rating")
print("\nCurrent recommendation: Option 1 (Keep as NaN) - represents missing/not rated")


# In[26]:


cyber_restos_df.to_csv('cleaned/cleaned_cyberjaya_restos.csv', index = False)
cyber_reviews_df.to_csv('cleaned/cleaned_cyberjaya_reviews.csv', index = False)

