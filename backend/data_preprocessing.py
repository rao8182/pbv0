"""
PashuBazaar ML Price Prediction Engine
Data Preprocessing Module
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
import pickle
from pathlib import Path
import json

# Constants
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MONTH_TO_NUM = {m: i for i, m in enumerate(MONTHS)}

LACTATION_STAGES = [
    'Fresh Calved (0–30 days)',
    '1–3 Months',
    '4–6 Months',
    '7–9 Months',
    '10+ Months'
]

BYAAT_ORDER = ['1st', '2nd', '3rd', '4th+']

MILK_CAPACITY_ORDER = ['Up to 10L', '10–13L', '13–16L']


def load_and_flatten_data(csv_path: str) -> pd.DataFrame:
    """
    Convert wide format (Jan-Dec columns) to long format.
    Each row becomes 12 rows (one per month).
    """
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()
    
    # Identify non-price columns
    id_cols = [col for col in df.columns if col not in MONTHS]
    
    # Melt wide to long format
    df_long = pd.melt(
        df,
        id_vars=id_cols,
        value_vars=MONTHS,
        var_name='calendar_month',
        value_name='price'
    )
    
    # Clean column names
    df_long = df_long.rename(columns={
        'Pashu Type': 'pashu_type',
        'Breed': 'breed',
        'Byaat': 'byaat',
        'Calf Status': 'calf_status',
        'Lactation Stage': 'lactation_stage',
        'Milk Capacity (Litres/Day)': 'milk_capacity',
        'Pregnancy Status': 'pregnancy_status'
    })
    
    return df_long


def encode_cyclical_month(df: pd.DataFrame) -> pd.DataFrame:
    """
    Encode calendar month as cyclical features using sin/cos transformation.
    This captures the circular nature of months (Dec is close to Jan).
    """
    df = df.copy()
    df['month_num'] = df['calendar_month'].map(MONTH_TO_NUM)
    
    # Cyclical encoding
    df['month_sin'] = np.sin(2 * np.pi * df['month_num'] / 12)
    df['month_cos'] = np.cos(2 * np.pi * df['month_num'] / 12)
    
    return df


def encode_ordinal_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Encode ordinal categorical features with their natural order.
    """
    df = df.copy()
    
    # Lactation stage - ordinal encoding
    lactation_map = {stage: i for i, stage in enumerate(LACTATION_STAGES)}
    df['lactation_stage_encoded'] = df['lactation_stage'].map(lactation_map)
    
    # Byaat - ordinal encoding
    byaat_map = {b: i for i, b in enumerate(BYAAT_ORDER)}
    df['byaat_encoded'] = df['byaat'].map(byaat_map)
    
    # Milk capacity - ordinal encoding
    milk_map = {m: i for i, m in enumerate(MILK_CAPACITY_ORDER)}
    df['milk_capacity_encoded'] = df['milk_capacity'].map(milk_map)
    
    # Pregnancy status - binary
    df['is_pregnant'] = (df['pregnancy_status'] == 'Pregnant').astype(int)
    
    # Calf status encoding
    calf_map = {'Male Calf': 2, 'Female Calf': 3, 'No Calf': 0}
    df['calf_status_encoded'] = df['calf_status'].map(calf_map).fillna(0)
    
    return df


def encode_categorical_features(df: pd.DataFrame) -> tuple:
    """
    Label encode remaining categorical features.
    Returns dataframe and encoders dict.
    """
    df = df.copy()
    encoders = {}
    
    # Breed encoding
    le_breed = LabelEncoder()
    df['breed_encoded'] = le_breed.fit_transform(df['breed'])
    encoders['breed'] = le_breed
    
    # Pashu type encoding
    le_pashu = LabelEncoder()
    df['pashu_type_encoded'] = le_pashu.fit_transform(df['pashu_type'])
    encoders['pashu_type'] = le_pashu
    
    return df, encoders


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full feature preparation pipeline.
    """
    df = encode_cyclical_month(df)
    df = encode_ordinal_features(df)
    df, encoders = encode_categorical_features(df)
    
    return df, encoders


def get_feature_columns():
    """
    Return list of feature columns for model training.
    """
    return [
        'breed_encoded',
        'pashu_type_encoded',
        'byaat_encoded',
        'lactation_stage_encoded',
        'milk_capacity_encoded',
        'is_pregnant',
        'calf_status_encoded',
        'month_sin',
        'month_cos',
        'month_num'
    ]


def save_preprocessed_data(df: pd.DataFrame, encoders: dict, output_dir: str):
    """
    Save preprocessed data and encoders for later use.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Save dataframe
    df.to_parquet(output_path / 'preprocessed_data.parquet', index=False)
    
    # Save encoders
    with open(output_path / 'encoders.pkl', 'wb') as f:
        pickle.dump(encoders, f)
    
    # Save feature metadata
    metadata = {
        'feature_columns': get_feature_columns(),
        'lactation_stages': LACTATION_STAGES,
        'byaat_order': BYAAT_ORDER,
        'milk_capacity_order': MILK_CAPACITY_ORDER,
        'months': MONTHS
    }
    with open(output_path / 'metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"Saved preprocessed data to {output_path}")


def main():
    """
    Main preprocessing pipeline.
    """
    csv_path = Path(__file__).parent / 'data' / 'cattle_prices.csv'
    output_dir = Path(__file__).parent / 'ml_model'
    
    print("Loading and flattening data...")
    df_long = load_and_flatten_data(csv_path)
    print(f"Long format shape: {df_long.shape}")
    
    print("Preparing features...")
    df_prepared, encoders = prepare_features(df_long)
    
    print("Saving preprocessed data...")
    save_preprocessed_data(df_prepared, encoders, output_dir)
    
    print("\nData Statistics:")
    print(f"Total samples: {len(df_prepared)}")
    print(f"Unique profiles: {len(df_prepared) // 12}")
    print(f"Price range: ₹{df_prepared['price'].min():,} - ₹{df_prepared['price'].max():,}")
    print(f"Mean price: ₹{df_prepared['price'].mean():,.0f}")
    
    return df_prepared, encoders


if __name__ == "__main__":
    main()
