"""
Train crop recommendation ML model using exact attributes from the user's dataset.
Extracts Min_Value and Max_Value for N, P, K, Temperature, Rainfall, and Humidity,
and generates multi-label training samples for the model.
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os

np.random.seed(42)

print("Loading dataset: Karnataka_Kharif_crop_Final_Data.csv")
try:
    df_raw = pd.read_csv("Karnataka_Kharif_crop_Final_Data.csv")
except Exception as e:
    df_raw = pd.read_csv("../Karnataka_Kharif_crop_Final_Data.csv")

# Extract the absolute min and max for each attribute per crop
print("Extracting dynamic crop profiles from dataset...")
profiles = {}

for crop in df_raw['Crop'].unique():
    crop_data = df_raw[df_raw['Crop'] == crop]
    profiles[crop] = {}
    
    # Map raw attributes to our ML feature names
    attr_map = {
        'Soil Nitrogen': 'N',
        'Soil Phosphorus': 'P',
        'Soil Potassium': 'K',
        'Temperature': 'temperature',
        'Rainfall': 'rainfall',
        'Humidity': 'humidity'
    }
    
    for raw_attr, ml_attr in attr_map.items():
        attr_data = crop_data[crop_data['Attribute'] == raw_attr]
        if not attr_data.empty:
            # Using ONLY the first stage of plant growth as requested by the user
            first_stage_data = attr_data.iloc[0]
            min_val = pd.to_numeric(first_stage_data['Min_Value'], errors='coerce')
            max_val = pd.to_numeric(first_stage_data['Max_Value'], errors='coerce')
            
            if pd.isna(min_val): min_val = 0
            if pd.isna(max_val): max_val = min_val + 10
            
            # Extract Optimum_Range if possible to find the realistic mean for the crop
            opt_strings = first_stage_data['Optimum_Range']
            opt_mean = None
            if pd.notna(opt_strings):
                try:
                    # Tries to parse things like "20-30" or "100"
                    opt_val = str(opt_strings).split('-')[0].strip()
                    opt_mean = float(opt_val)
                except Exception:
                    pass
            
            # If we couldn't parse opt_mean, just use the center of min/max
            if opt_mean is None:
                opt_mean = ((min_val + max_val) / 2.0) if pd.notna(min_val) else 50
                
            # Create a moderately wide bound around the distinct mean to separate crops but allow real-world inputs
            # Climate data naturally fluctuates widely so we give it 40% variance, whereas N,P,K are kept tighter at 15%
            variance_pct = 0.40 if raw_attr in ['Temperature', 'Rainfall', 'Humidity'] else 0.15
            tight_min = opt_mean - (opt_mean * variance_pct)
            tight_max = opt_mean + (opt_mean * variance_pct)
            
            if tight_max <= tight_min:
                tight_max = tight_min + 5
                
            profiles[crop][ml_attr] = (tight_min, tight_max)
        else:
            # Fallback if an attribute is missing for a specific crop
            base_val = 30 + (list(df_raw['Crop'].unique()).index(crop) * 2)
            profiles[crop][ml_attr] = (base_val, base_val + 5)

DISTRICTS = df_raw['District'].dropna().unique().tolist()
if not DISTRICTS:
    DISTRICTS = ["Unknown"]

print("Generating multi-label training data from dynamic profiles...")
# Generate 5,000 smart random farm environments 
n_samples = 5000
rows = []
crops_list = list(profiles.keys())

for i in range(n_samples):
    # Pick a random "target" crop to bias this row's generation so we hit a box
    target_crop = np.random.choice(crops_list)
    prof = profiles[target_crop]
    
    # Generate around the target crop's boundaries, padded by an extra 30% to drift in and out
    def rand_val(bmin, bmax):
        padding = (bmax - bmin) * 0.3
        return np.random.uniform(max(0, bmin - padding), bmax + padding)
        
    row = {
        "N": round(rand_val(*prof["N"]), 2),
        "P": round(rand_val(*prof["P"]), 2),
        "K": round(rand_val(*prof["K"]), 2),
        "temperature": round(rand_val(*prof["temperature"]), 2),
        "humidity": round(rand_val(*prof["humidity"]), 2),
        "rainfall": round(rand_val(*prof["rainfall"]), 2),
        "district": np.random.choice(DISTRICTS)
    }
    
    # Multi-label checker: Can this crop survive in this farm scenario?
    for crop in crops_list:
        c_prof = profiles[crop]
        target = 1  # Assume it can survive
        
        for attr in ['N', 'P', 'K', 'temperature', 'humidity', 'rainfall']:
            c_min, c_max = c_prof[attr]
            val = row[attr]
            # giving a 20% biological survival pad to the strict boundaries
            if val < (c_min * 0.8) or val > (c_max * 1.2):
                target = 0
                break
                
        row[crop] = target
        
    rows.append(row)

df = pd.DataFrame(rows)
print(f"Training samples generated: {len(df)}")
print("Class summary (Positive examples per crop):")
print(df[crops_list].sum())

# Encode district
district_encoder = LabelEncoder()
df["district_encoded"] = district_encoder.fit_transform(df["district"])

# Features and multi-label targets
FEATURES = ["N", "P", "K", "temperature", "humidity", "rainfall", "district_encoded"]
X = df[FEATURES]
y = df[crops_list]

# Train/test split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

print("\nTraining Multi-Output Random Forest model...")
model = RandomForestClassifier(
    n_estimators=300, 
    max_depth=15, 
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42, 
    n_jobs=-1
)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"\nExact Match Accuracy (Multi-Label Evaluation): {accuracy * 100:.2f}%")

# Save models relative to the currently executed file
script_dir = os.path.dirname(os.path.abspath(__file__))
os.makedirs(script_dir, exist_ok=True)

joblib.dump(model, os.path.join(script_dir, "crop_model.joblib"))
joblib.dump(district_encoder, os.path.join(script_dir, "district_encoder.joblib"))
joblib.dump(crops_list, os.path.join(script_dir, "crop_classes.joblib"))

print(f"\nModel saved to {script_dir}/crop_model.joblib")
print(f"District encoder saved to {script_dir}/district_encoder.joblib")
print(f"Crop classes saved to {script_dir}/crop_classes.joblib")
