from fastapi import APIRouter
import pandas as pd
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import requests
import google.generativeai as genai
import os

# District Coordinates for Karnataka
DISTRICT_COORDINATES = {
    'Bagalkot': (16.1812, 75.6958),
    'Ballari': (15.1394, 76.9214),
    'Belagavi': (15.8497, 74.4977),
    'Bengaluru Rural': (13.2307, 77.4981),
    'Bengaluru Urban': (12.9716, 77.5946),
    'Bidar': (17.9104, 77.5020),
    'ChamarajNagar': (11.9261, 76.9400),
    'Chikkaballapur': (13.4355, 77.7275),
    'Chikkamagaluru': (13.3161, 75.7720),
    'Chikkamägaluru': (13.3161, 75.7720), 
    'Chitradurga': (14.2251, 76.4005),
    'Chltradurga': (14.2251, 76.4005), 
    'DakshinaKannada': (12.8700, 74.8800),
    'Davangere': (14.4644, 75.9218),
    'Dharwad': (15.4589, 75.0078),
    'Dha rwad': (15.4589, 75.0078), 
    'Gadag': (15.4246, 75.6268),
    'Hasan': (13.0072, 76.1029),
    'Haveri': (14.7954, 75.4019),
    'Kalaburgi': (17.3297, 76.8343),
    'Kodagu': (12.4244, 75.7382),
    'Kolar': (13.1363, 78.1291),
    'Koppal': (15.3463, 76.1554),
    'Mandya': (12.5218, 76.8951),
    'Mysuru': (12.2958, 76.6394),
    'Raichur': (16.2076, 77.3556),
    'Ramanagara': (12.7150, 77.2813),
    'Shivamogga': (13.9299, 75.5681),
    'Shjvamogga': (13.9299, 75.5681), 
    'Tumakuru': (13.3392, 77.1140),
    'Udupi': (13.3409, 74.7421),
    'UttarKannada': (14.7997, 74.8193),
    'Vijayanagara': (15.1394, 76.9214),
    'Vijayapura': (16.8302, 75.7100),
    'Yadgiri': (16.7679, 77.1352),
}

router = APIRouter()

# Load the dataset globally
try:
    df = pd.read_csv('../Karnataka_Kharif_crop_Final_Data.csv')
except Exception as e:
    df = pd.DataFrame()
    print(f"Error loading dataset in planner module: {e}")

class PlanRequest(BaseModel):
    crop: str

class RiskRequest(BaseModel):
    crop: str
    stage: str
    attribute: str
    value: float

@router.post("/generate_task_plan")
def generate_task_plan(data: PlanRequest):
    if df.empty:
        return {"error": "Dataset not loaded"}
    
    crop_df = df[df['Crop'].str.lower() == data.crop.lower()]
    if crop_df.empty:
        return {"error": "Crop not found in dataset"}
    
    # Extract unique stages sequentially
    stages = crop_df[['Stage', 'Recommended_Task_Window', 'Stage_Cost_INR_per_acre', 'Govt_Sowing_Window', 'Govt_Harvest_Window']].drop_duplicates(subset=['Stage'])
    
    plan = []
    # Using enumerate as a proxy for timeline days, but real dates are in 'Recommended_Task_Window'
    for idx, row in stages.iterrows():
        plan.append({
            "step": row['Stage'],
            "window": row['Recommended_Task_Window'],
            "cost": row['Stage_Cost_INR_per_acre'],
            "sowing": row['Govt_Sowing_Window'],
            "harvest": row['Govt_Harvest_Window']
        })
    return {"crop": data.crop, "plan": plan}

@router.post("/check_crop_risk")
def check_crop_risk(data: RiskRequest):
    if df.empty:
        return {"error": "Dataset not loaded"}
    
    # Filter by crop, stage, attribute
    cond = (df['Crop'].str.lower() == data.crop.lower()) & \
           (df['Stage'].str.lower() == data.stage.lower()) & \
           (df['Attribute'].str.lower().str.contains(data.attribute.lower()))
    
    row_df = df[cond]
    if row_df.empty:
        # Fallback to general crop + attribute if stage is not specifically outlined
        fallback_cond = (df['Crop'].str.lower() == data.crop.lower()) & \
                        (df['Attribute'].str.lower().str.contains(data.attribute.lower()))
        row_df = df[fallback_cond]
        if row_df.empty:
            return {"status": "Unknown", "message": "No thresholds defined for this"}
    
    row = row_df.iloc[0]
    val = data.value
    
    # Parsing min/max to numbers for simple categorization
    try:
        opt_min, opt_max = map(float, str(row['Optimum_Range']).replace('°C','').replace('kg/ha','').replace('mm','').replace('cm','').split('-'))
        if opt_min <= val <= opt_max:
            return {"status": "Optimum", "risk": "Low", "action": "Maintain optimal conditions"}
        elif val < opt_min:
            return {"status": "Low", "risk": row['Very_Low_Risk'], "action": row['Very_Low_Action']}
        else:
            return {"status": "High", "risk": row['Very_High_Risk'], "action": row['Very_High_Action']}
    except:
        return {"status": "Unknown", "message": "Could not parse threshold ranges"}

class FertRequest(BaseModel):
    N: float
    P: float
    K: float
    crop: str

@router.post("/recommend_fertilizer")
def recommend_fertilizer(data: FertRequest):
    """
    Looks up standard dataset nitrogen, phosphorus, potassium actions for the given crop.
    """
    recommendations = []
    
    for nutrient, val in [("Nitrogen", data.N), ("Phosphorus", data.P), ("Potassium", data.K)]:
        cond = (df['Crop'].str.lower() == data.crop.lower()) & (df['Attribute'].str.contains(nutrient))
        row_df = df[cond]
        if not row_df.empty:
            row = row_df.iloc[0]
            try:
                opt_min, opt_max = map(float, str(row['Optimum_Range']).replace('kg/ha','').split('-'))
                if val < opt_min:
                    recommendations.append({"nutrient": nutrient, "status": "Low", "action": row['Very_Low_Action']})
                elif val > opt_max:
                    recommendations.append({"nutrient": nutrient, "status": "High", "action": row['Very_High_Action']})
                else:
                    recommendations.append({"nutrient": nutrient, "status": "Optimal", "action": "None"})
            except:
                pass
                
    if not recommendations:
        # Fallback generic rules
        if data.N < 50: recommendations.append({"nutrient": "Nitrogen", "status": "Low", "action": "Apply 50kg/ha Urea"})
        if data.P < 20: recommendations.append({"nutrient": "Phosphorus", "status": "Low", "action": "Apply DAP"})
        if data.K < 30: recommendations.append({"nutrient": "Potassium", "status": "Low", "action": "Apply MOP"})
        
    return {"crop": data.crop, "recommendations": recommendations}


class DailyFeedback(BaseModel):
    date: str
    rating: int  # 1-5
    comments: str

class WorksheetRequest(BaseModel):
    crop: str
    start_date: str  # YYYY-MM-DD
    district: str
    latitude: float
    longitude: float
    language: str = "English"
    day_number: Optional[int] = None
    feedback_history: List[DailyFeedback] = []

@router.post("/generate_daily_worksheet")
def generate_daily_worksheet(data: WorksheetRequest):
    if df.empty:
        return {"error": "Dataset not loaded"}
    
    # 1. Calculate elapsed days and target date
    elapsed_days: int = 0
    target_date = datetime.now()
    try:
        if data.start_date:
            start = datetime.strptime(data.start_date, "%Y-%m-%d")
        else:
            start = target_date # Fallback to today
            
        today = datetime.now()
        if data.day_number is not None:
            elapsed_days = data.day_number
            target_date = start + timedelta(days=elapsed_days)
        else:
            elapsed_days = (today - start).days
            if elapsed_days < 0:
                target_date = start # Use the future start date as the target
            else:
                target_date = today # Default to today if tracking normally
    except ValueError:
        return {"error": "Invalid date format, use YYYY-MM-DD"}

    # 2. Map elapsed days to the current stage
    crop_df = df[df['Crop'].str.lower() == data.crop.lower()].drop_duplicates(subset=['Stage'])
    
    if crop_df.empty:
        return {"error": f"Crop '{data.crop}' not found in dataset"}
        
    stages = crop_df['Stage'].tolist()
    
    if elapsed_days < 0:
        stage_idx = 0
        current_stage = stages[0]
        days_context = f"The user plans to START growing {data.crop} on {data.start_date} (in {abs(elapsed_days)} days). Provide preparation tasks for {target_date.strftime('%Y-%m-%d')}."
    else:
        stage_idx = min(elapsed_days // 25, len(stages) - 1)
        current_stage = stages[stage_idx]
        days_context = f"The user started growing {data.crop} on {data.start_date} ({elapsed_days} days ago). Planning for date: {target_date.strftime('%Y-%m-%d')}."
    
    # Get the dataset row for context
    active_row = crop_df.iloc[stage_idx]
    optimum_temp = active_row['Optimum_Range']

    # 3. Fetch Weather Forecast from Open-Meteo for the Target Date
    weather_context = f"Weather data requested for {target_date.strftime('%Y-%m-%d')}."
    
    # Override lat/lon if district is in mapping
    lat, lon = data.latitude, data.longitude
    if data.district in DISTRICT_COORDINATES:
        lat, lon = DISTRICT_COORDINATES[data.district]
        
    try:
        target_date_str = target_date.strftime("%Y-%m-%d")
        # Check if date is within 16-day forecast range
        today_date = datetime.now().date()
        diff_days = (target_date.date() - today_date).days
        
        if 0 <= diff_days <= 15:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=auto&start_date={target_date_str}&end_date={target_date_str}"
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                w_data = resp.json()
                daily = w_data.get('daily', {})
                if daily and daily.get('temperature_2m_max'):
                    max_t = daily['temperature_2m_max'][0]
                    min_t = daily['temperature_2m_min'][0]
                    rain = daily['precipitation_sum'][0]
                    weather_context = f"Forecast for {target_date_str} in {data.district}: Max Temp {max_t}°C, Min Temp {min_t}°C, Rainfall {rain}mm"
                else:
                    weather_context = f"Weather forecast unavailable for {target_date_str}. Advise based on standard Karnataka seasonal conditions."
            else:
                weather_context = f"Weather service unavailable for {target_date_str}."
        else:
            weather_context = f"Weather forecast for {target_date_str} is too far in the future. Advise based on standard Karnataka seasonal conditions."
    except Exception as e:
        print("Weather fetch failed:", e)

    # 4. Integrate User Feedback
    feedback_context = "No previous feedback."
    if data.feedback_history:
        last_feedback = data.feedback_history[-1]
        feedback_context = f"Yesterday's Feedback Rating ({last_feedback.rating}/5): {last_feedback.comments}"

    # 5. Query Gemini
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"error": "GEMINI_API_KEY not configured."}
        
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
You are an expert agronomist AI helping a farmer in {data.district}, Karnataka.
{days_context}
The plant is currently in the **{current_stage}** stage.
Dataset Optimums for this stage: {optimum_temp}.
Dataset Reference Sites used: {active_row['Reference_Source']}

{weather_context}
{feedback_context}

Please generate an interactive, highly specific, and actionable Daily Worksheet for TODAY.
IMPORTANT: You must write your entire response in {data.language}. If {data.language} is not English, ensure all headers and checklist items are accurately translated.

Provide your output strictly adhering to these Markdown headers:
### 🌤️ Weather Adaptation
### 📋 Today's Priority Tasks
### 💡 Expert Advice (Based on references & feedback)

CRITICAL FORMATTING INSTRUCTION: 
For "Today's Priority Tasks", you MUST structure the tasks chronologically from Morning till Night. Break down all actions into very small, easily digestible bullet points suitable for a complete beginner who knows nothing about farming. DO NOT use long paragraphs anywhere.

You MUST format EVERY task as a raw HTML checkbox checklist within chronological sub-headers, so it renders interactively on a webpage. 

Example Structure:
<h4>🌅 Morning (6:00 AM - 10:00 AM)</h4>
<ul>
  <li><input type="checkbox" id="task1" /> <label for="task1">Short, simple action 1</label></li>
  <li><input type="checkbox" id="task2" /> <label for="task2">Short, simple action 2</label></li>
</ul>
<h4>☀️ Afternoon (2:00 PM - 5:00 PM)</h4>
<ul>
  <li><input type="checkbox" id="task3" /> <label for="task3">Short action 3</label></li>
</ul>

Do NOT use markdown '- [ ]' checkboxes. Use the exact HTML `<ul><li><input type="checkbox">` structure shown above. Keep the rest of the text as standard Markdown.

Keep it practical and localized. Do not just quote standard knowledge, but adapt it to the fact that {days_context}, the current weather, and directly address any issues raised in yesterday's feedback if applicable.
    """
    
    try:
        response = model.generate_content(prompt)
        return {
            "day_number": elapsed_days + 1,
            "current_stage": current_stage,
            "worksheet_markdown": response.text,
            "weather": weather_context
        }
    except Exception as e:
        return {"error": f"Gemini API failure: {str(e)}"}
