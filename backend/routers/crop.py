from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import joblib
import pandas as pd
import os

router = APIRouter()

MODEL_PATH = "ml/crop_model.joblib"
CROP_CLASSES_PATH = "ml/crop_classes.joblib"
DIST_ENCODER_PATH = "ml/district_encoder.joblib"

# Load models globally if available
try:
    if os.path.exists(MODEL_PATH) and os.path.exists(CROP_CLASSES_PATH) and os.path.exists(DIST_ENCODER_PATH):
        model = joblib.load(MODEL_PATH)
        crop_classes = joblib.load(CROP_CLASSES_PATH)
        dist_encoder = joblib.load(DIST_ENCODER_PATH)
    else:
        model = None
        crop_classes = None
        dist_encoder = None
except Exception as e:
    model = None
    crop_classes = None
    dist_encoder = None
    print(f"Error loading model: {e}")

# Load dataset for Hybrid AI Guardrails (Fact-Checker)
try:
    if os.path.exists("../Karnataka_Kharif_crop_Final_Data.csv"):
        df_rules = pd.read_csv("../Karnataka_Kharif_crop_Final_Data.csv")
    elif os.path.exists("Karnataka_Kharif_crop_Final_Data.csv"):
        df_rules = pd.read_csv("Karnataka_Kharif_crop_Final_Data.csv")
    else:
        df_rules = None
except Exception as e:
    df_rules = None
    print(f"Error loading rules CSV: {e}")

class CropRequest(BaseModel):
    N: float
    P: float
    K: float
    temperature: float
    humidity: float
    rainfall: float
    district: str

@router.post("/predict_crop")
def predict_crop(data: CropRequest):
    """
    Predicts the best crop given N, P, K, temperature, humidity, and rainfall.
    """
    if model is None or crop_classes is None or dist_encoder is None:
        raise HTTPException(status_code=500, detail="ML Model not loaded.")
    
    # Safe encoding for district
    try:
        if data.district in dist_encoder.classes_:
            dist_encoded = dist_encoder.transform([data.district])[0]
        else:
            # Fallback to the first class if district is unknown
            dist_encoded = dist_encoder.transform([dist_encoder.classes_[0]])[0]
    except Exception:
        dist_encoded = 0

    # Normalize extreme weather values for ML. Random Forests perform poorly strictly outside their trained feature bounds.
    # The dataset generates rainfall mostly between 20-200. Geolocation monthly rainfall might be 300+.
    # The dataset generates humidity mostly between 40-90%. 
    calc_rain = min(data.rainfall, 250)
    calc_humid = min(max(data.humidity, 30), 100)
    calc_N = min(data.N, 140)
    calc_P = min(data.P, 100)
    calc_K = min(data.K, 100)
    calc_TEMP = min(max(data.temperature, 15), 45)

    # Create DataFrame for prediction. Feature order must match exactly what we trained on
    # FEATURES = ["N", "P", "K", "temperature", "humidity", "rainfall", "district_encoded"]
    input_df = pd.DataFrame([{
        "N": calc_N,
        "P": calc_P,
        "K": calc_K,
        "temperature": calc_TEMP,
        "humidity": calc_humid,
        "rainfall": calc_rain,
        "district_encoded": dist_encoded
    }])
    
    try:
        # Predict probability. Multi-Label RF returns a list of arrays.
        raw_probs = model.predict_proba(input_df)
        
        # Compile list of (crop_name, probability_of_1)
        crop_probs = []
        for i, crop_name in enumerate(crop_classes):
            # scikit-learn standard for multi-output: raw_probs[i] is an array of shape (1, 2)
            # where [0][1] is the probability of class 1. (Sometimes if a class never had a 0, it's shape (1,1))
            try:
                prob = raw_probs[i][0][1]
            except IndexError:
                prob = raw_probs[i][0][0]
            crop_probs.append((crop_name, prob))
            
        # Sort descending by probability to get top 3
        crop_probs.sort(key=lambda x: x[1], reverse=True)
        top_3_crops = crop_probs[:3]
        
        recommendations = []
        
        # User input mapping for fact-checking
        input_map = {
            'Soil Nitrogen': data.N,
            'Soil Phosphorus': data.P,
            'Soil Potassium': data.K,
            'Temperature': data.temperature,
            'Rainfall': data.rainfall,
            'Humidity': data.humidity
        }
        
        for crop_name, raw_confidence in top_3_crops:
            # We don't artificially scale anymore because multi-label generates native independent 0-100% confidence!
            relative_confidence = min(max(raw_confidence, 0.0), 1.0)
                
            warnings = []
            
            # Hybrid AI Fact-Checker Guardrails
            if df_rules is not None:
                crop_rules = df_rules[df_rules['Crop'].str.lower() == crop_name.lower()]
                for attr_name, user_val in input_map.items():
                    attr_data = crop_rules[crop_rules['Attribute'] == attr_name]
                    if not attr_data.empty:
                        min_val = pd.to_numeric(attr_data.iloc[0]['Min_Value'], errors='coerce')
                        max_val = pd.to_numeric(attr_data.iloc[0]['Max_Value'], errors='coerce')
                        if pd.notna(max_val) and user_val > max_val:
                            warnings.append(f"Your {attr_name} ({user_val}) is too high for this crop. Max allowed is {max_val}.")
                        elif pd.notna(min_val) and user_val < min_val:
                            warnings.append(f"Your {attr_name} ({user_val}) is too low for this crop. Min required is {min_val}.")
                            
            recommendations.append({
                "crop": crop_name,
                "confidence": float(relative_confidence),
                "warnings": warnings
            })
        
        return {
            "recommended_crop": recommendations[0]["crop"],
            "confidence": float(recommendations[0]["confidence"]),
            "top_3": recommendations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {e}")
