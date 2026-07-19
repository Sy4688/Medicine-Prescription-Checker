import streamlit as st
import requests
from PIL import Image
import io

import os
# Fallback to local API endpoint if not configured in production settings
API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="PrescriberAI Dashboard", layout="wide", page_icon="🏥")

# Top Header
st.title("🏥 PrescriberAI - Clinical Decision Support System")
st.write("Scan physical prescriptions instantly to isolate structured medication data, map chemical drug classes, and catch severe clinical conflicts.")
st.markdown("---")

# Layout Columns
col1, col2 = st.columns([1, 2])

with col1:
    st.header("📸 Upload Prescription")
    uploaded_file = st.file_uploader("Drop a photo or scan of the prescription here...", type=["png", "jpg", "jpeg"])
    
    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption='Uploaded Prescription Image', use_container_width=True)

# Processing and Displaying Results
if uploaded_file is not None:
    with col2:
        st.header("🧠 Real-time Clinical Analysis")
        with st.spinner("Processing prescription pipeline and running databases..."):
            # Convert image back to bytes for API transmission
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format=image.format or 'PNG')
            img_byte_arr = img_byte_arr.getvalue()
            
            # Formulate payload
            files = {"file": (uploaded_file.name, img_byte_arr, uploaded_file.type)}
            
            try:
                # Trigger FastAPI backend
                response = requests.post(f"{API_URL}/analyze-prescription/", files=files)
                
                if response.status_code == 200:
                    data = response.json()
                    st.success("Analysis Engine Finished Successfully!")
                    
                    # 1. Extracted Prescription Metadata
                    st.subheader("📋 Extraction Details")
                    p_reg = data["extracted_prescription"].get("practitioner_registration") or "None Detected"
                    allergies = data["extracted_prescription"].get("allergies_mentioned") or []
                    
                    meta_col1, meta_col2 = st.columns(2)
                    meta_col1.metric("Doctor Reg No.", p_reg)
                    meta_col2.metric("Patient Allergies Listed", ", ".join(allergies) if allergies else "None")
                    
                    # Medications Table
                    meds = data["extracted_prescription"].get("medications", [])
                    st.markdown("### 💊 Medications Found")
                    st.table(meds)
                    
                    # 2. Clinical safety Analysis
                    st.subheader("🛡️ Safety Diagnostics")
                    report = data["clinical_safety_analysis"]
                    
                    # Mapped Class IDs
                    with st.expander("🔍 Internal Drug-to-Class DB Mapping"):
                        st.json(report["identified_medications"])
                        
                    # Interactions
                    st.markdown("### ⚠️ Interactions Scan")
                    interactions = report.get("interactions", [])
                    if not interactions:
                        st.info("No active cross-class interactions found inside clinical databases.")
                    else:
                        for item in interactions:
                            risk = item.get("risk_level", "UNKNOWN").upper()
                            drugs = item.get("drugs_involved")
                            outcome = item.get("outcome")
                            
                            if "MAJOR" in risk or "SEVERE" in risk:
                                st.error(f"🚨 **{item.get('type')} (MAJOR)**: {drugs}\n\n**Clinical Warning:** {outcome}")
                            else:
                                st.warning(f"⚠️ **{item.get('type')} (Moderate)**: {drugs}\n\n**Clinical Warning:** {outcome}")
                                
                    # Synergies
                    st.markdown("### 🤝 Therapeutic Synergies")
                    synergies = report.get("synergies", [])
                    if not synergies:
                        st.info("No complementary dynamic pathways noted.")
                    else:
                        for syn in synergies:
                            drugs = syn.get("drugs_involved")
                            st.success(f"🟢 **{syn.get('synergy_type')} Synergy**: {drugs}\n\n**Therapeutic Benefit:** {syn.get('benefit')}")
                            
                else:
                    st.error(f"FastAPI Server returned an error ({response.status_code}): {response.text}")
                    
            except Exception as e:
                st.error(f"Could not connect to backend server. Make sure your local Uvicorn process is active on port 8000!")
                st.info(f"Technical error: {e}")