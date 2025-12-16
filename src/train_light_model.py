import pandas as pd
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error
import warnings
warnings.filterwarnings('ignore')

print("🌾 Training Lightweight Model...")
print("="*60)

# Load data
df = pd.read_csv('mp_variety_prices_history.csv')
print(f"Total records: {len(df)}")

# Sample data if too large (use 100k rows max)
if len(df) > 100000:
    df = df.sample(n=100000, random_state=42)
    print(f"Sampled to: {len(df)} rows")

df['Arrival_Date'] = pd.to_datetime(df['Arrival_Date'], format='%d/%m/%Y', errors='coerce')
df = df.dropna(subset=['Arrival_Date', 'Modal_Price', 'Min_Price', 'Max_Price'])

# Features
df['Year'] = df['Arrival_Date'].dt.year
df['Month'] = df['Arrival_Date'].dt.month
df['Day'] = df['Arrival_Date'].dt.day
df['DayOfWeek'] = df['Arrival_Date'].dt.dayofweek
df['Quarter'] = df['Arrival_Date'].dt.quarter
df['WeekOfYear'] = df['Arrival_Date'].dt.isocalendar().week

# Encode categoricals
label_encoders = {}
for col in ['State', 'District', 'Market', 'Commodity', 'Variety', 'Grade']:
    le = LabelEncoder()
    df[f'{col}_encoded'] = le.fit_transform(df[col].astype(str))
    label_encoders[col] = le

# Feature columns
feature_columns = [
    'State_encoded', 'District_encoded', 'Market_encoded',
    'Commodity_encoded', 'Variety_encoded', 'Grade_encoded',
    'Year', 'Month', 'Day', 'DayOfWeek', 'Quarter', 'WeekOfYear'
]

X = df[feature_columns]

# Train models
models = {}
scalers = {}

for price_col in ['Modal_Price', 'Min_Price', 'Max_Price']:
    price_type = price_col.split('_')[0].lower()
    print(f"\n{'='*40}")
    print(f"Training {price_col}...")
    print(f"{'='*40}")
    
    y = df[price_col]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Scale
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # VERY LIGHTWEIGHT MODEL
    model = RandomForestRegressor(
        n_estimators=20,        # Only 20 trees
        max_depth=8,            # Shallow depth
        min_samples_split=20,
        min_samples_leaf=10,
        max_features='sqrt',
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(X_train_scaled, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test_scaled)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    print(f"MAE: ₹{mae:.2f}")
    print(f"R² Score: {r2:.4f}")
    
    models[price_type] = model
    scalers[price_type] = scaler

# Save
model_data = {
    'models': models,
    'scalers': scalers,
    'label_encoders': label_encoders,
    'feature_columns': feature_columns
}

with open('crop_price_model.pkl', 'wb') as f:
    pickle.dump(model_data, f, protocol=4)

print("\n" + "="*60)
print("✅ Lightweight model saved!")
print("="*60)

# Check file size
import os
size_mb = os.path.getsize('crop_price_model.pkl') / (1024*1024)
print(f"Model size: {size_mb:.2f} MB")