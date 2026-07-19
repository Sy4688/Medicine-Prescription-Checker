import io
import json
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types
from pydantic import BaseModel
from typing import List, Optional
from PIL import Image

load_dotenv()

import os
load_dotenv()

# --- DEBUGGING SCRIPT (Remove this after testing!) ---
debug_key = os.environ.get("GEMINI_API_KEY")
if debug_key:
    print(f"🔑 Key Detected! Length: {len(debug_key)} characters")
    print(f"🔑 Starts with: {debug_key[:6]} | Ends with: {debug_key[-4:]}")
else:
    print("❌ No GEMINI_API_KEY was found in your environment variables!")
# -----------------------------------------------------
app = FastAPI(title="Prescription Analyzer Engine")

# --- ENABLE CORS FOR SECURITY ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all domains to communicate with your API
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the Gemini Client
client = genai.Client()

# --- LOAD DATA TABLES ---
try:
    print("Loading clinical databases...")
    stem_table = pd.read_csv("data/stem_table.csv")
    exception_table = pd.read_csv("data/exception_drug_table.csv")
    interaction_table = pd.read_csv("data/interaction_table.csv")
    exp_int_table = pd.read_csv("data/exp_int_table.csv")
    synergism_table = pd.read_csv("data/synergism.csv")
    class_table = pd.read_csv("data/class_table.csv")
    
    # Clean whitespace and fix the Pandas object/string warning
    for df in [stem_table, exception_table, interaction_table, exp_int_table, synergism_table, class_table]:
        df.columns = df.columns.str.strip()
        # Explicitly targets string/object columns safely to avoid warnings
        for col in df.select_dtypes(include=['object', 'string']).columns:
            df[col] = df[col].astype(str).str.strip()
            
    print("Databases loaded successfully!")
except Exception as e:
    print(f"Error loading CSV files. Details: {e}")

# --- CLINICAL ROUTING ENGINE ---

def identify_drug_class(drug_name: str) -> Optional[str]:
    """Finds the Class ID of a drug using exception rules first, then stems."""
    clean_name = drug_name.strip().lower()
    
    exception_match = exception_table[exception_table['Drug'].str.lower() == clean_name]
    if not exception_match.empty:
        return str(exception_match.iloc[0]['Class ID'])
        
    for _, row in stem_table.iterrows():
        stem = str(row['Stem']).lower()
        if clean_name.endswith(stem):
            return str(row['Class ID'])
            
    return None

# --- CLINICAL EVALUATION ENGINE ---

def evaluate_prescription_logic(drug_names: List[str]):
    """Scans a list of drugs for interactions, exception conflicts, and synergies."""
    analysis_results = {
        "identified_medications": [],
        "interactions": [],
        "synergies": []
    }
    
    mapped_drugs = []
    for name in drug_names:
        class_id = identify_drug_class(name)
        mapped_drugs.append({"name": name, "class_id": class_id})
        analysis_results["identified_medications"].append({
            "drug": name, 
            "class_id": class_id or "Unknown Class"
        })

    num_drugs = len(mapped_drugs)
    for i in range(num_drugs):
        for j in range(i + 1, num_drugs):
            drug1 = mapped_drugs[i]
            drug2 = mapped_drugs[j]
            
            d1_name, d1_class = drug1["name"].lower(), drug1["class_id"]
            d2_name, d2_class = drug2["name"].lower(), drug2["class_id"]
            
            # Check Exception Interactions
            exp_match = exp_int_table[
                ((exp_int_table['Drug A'].str.lower() == d1_name) & (exp_int_table['Drug B/Class'].str.lower() == d2_name)) |
                ((exp_int_table['Drug A'].str.lower() == d1_name) & (exp_int_table['Drug B/Class'] == d2_class)) |
                ((exp_int_table['Drug A'].str.lower() == d2_name) & (exp_int_table['Drug B/Class'].str.lower() == d1_name)) |
                ((exp_int_table['Drug A'].str.lower() == d2_name) & (exp_int_table['Drug B/Class'] == d1_class))
            ]
            for _, row in exp_match.iterrows():
                if str(row['Risk']).upper() != "NONE":
                    analysis_results["interactions"].append({
                        "type": "Exception Interaction",
                        "drugs_involved": f"{drug1['name']} + {drug2['name']}",
                        "risk_level": row['Risk'],
                        "outcome": row['Clinical outcome']
                    })
            
            # Check Class-to-Class Interactions
            if d1_class and d2_class:
                class_match = interaction_table[
                    ((interaction_table['Class A'] == d1_class) & (interaction_table['Class B'] == d2_class)) |
                    ((interaction_table['Class A'] == d2_class) & (interaction_table['Class B'] == d1_class))
                ]
                for _, row in class_match.iterrows():
                    analysis_results["interactions"].append({
                        "type": "Class Interaction",
                        "drugs_involved": f"{drug1['name']} ({d1_class}) + {drug2['name']} ({d2_class})",
                        "risk_level": row['Risk'],
                        "outcome": row['Clinical outcome']
                    })
            
            # Check Synergies
            syn_match = synergism_table[
                ((syn_match_df := synergism_table)['Drug A'].str.lower() == d1_name) & (syn_match_df['Drug B'].str.lower() == d2_name) |
                ((syn_match_df := synergism_table)['Drug A'].str.lower() == d2_name) & (syn_match_df['Drug B'].str.lower() == d1_name)
            ]
            for _, row in syn_match.iterrows():
                analysis_results["synergies"].append({
                    "drugs_involved": f"{drug1['name']} + {drug2['name']}",
                    "synergy_type": row['Type'],
                    "benefit": row['Clinical Outcome']
                })
                
    return analysis_results

# --- AI DATA STRUCTURES ---

class Medication(BaseModel):
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None

class PrescriptionData(BaseModel):
    practitioner_registration: Optional[str] = None
    allergies_mentioned: List[str] = []
    medications: List[Medication]

# --- INTEGRATED API ENDPOINTS ---

@app.post("/analyze-prescription/")
async def analyze_prescription(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload a valid image file.")
    
    try:
        # 1. Read the uploaded image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # 2. Command Gemini to extract data points structured as JSON
        prompt = (
            "You are a medical data extraction assistant. Analyze this prescription image. "
            "Extract the doctor's registration number, any listed patient allergies, and the "
            "list of medications (names, dosages, and frequencies)."
        )
        
        # We try the high-performance gemini-3.5-flash model first
        try:
            print("Sending request to primary engine (gemini-3.5-flash)...")
            response = client.models.generate_content(
                model='gemini-3.5-flash',
                contents=[image, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=PrescriptionData,
                    temperature=0.1
                ),
            )
        except Exception as primary_error:
            # If Google's servers are overloaded (503), we seamlessly failover to the ultra-stable gemini-2.5-flash
            print(f"⚠️ Primary model overloaded or busy. Falling back to stable gemini-2.5-flash... Error: {primary_error}")
            response = client.models.generate_content(
                model='gemini-3.1-flash-lite',
                contents=[image, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=PrescriptionData,
                    temperature=0.1
                ),
            )
        
        # Convert Gemini's string response into a Python dictionary
        extracted_data = json.loads(response.text)
        
        # 3. Compile a simple list of drug names found by the AI
        drug_names = [med["name"] for med in extracted_data["medications"] if "name" in med]
        
        # 4. Process that list through our clinical evaluation engine
        clinical_report = evaluate_prescription_logic(drug_names)
        
        # 5. Return a unified intelligence dashboard structure
        return {
            "status": "Success",
            "extracted_prescription": extracted_data,
            "clinical_safety_analysis": clinical_report
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing server engine pipeline: {str(e)}")