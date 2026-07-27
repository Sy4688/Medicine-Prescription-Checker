# Medicine Prescription Checker

A clinical decision support system that analyzes prescription data and helps identify potential medication-related risks such as adverse drug interactions, duplicate therapy, and beneficial drug combinations.

The system uses prescription image processing, structured drug knowledge databases, and rule-based analysis to generate a medication safety report.

This project focuses on assisting healthcare professionals by reducing manual effort in checking medication compatibility and improving prescription review efficiency.

---

# Overview

When multiple medications are prescribed together, identifying possible drug interactions can become complex. 

This application analyzes prescription images, extracts medication details, maps drugs to their pharmacological classes, and evaluates them against predefined interaction and synergism databases.

The system performs:

- Medication extraction from prescription images
- Drug classification based on pharmacological classes
- Detection of drug-drug interactions
- Detection of class-level interactions
- Identification of synergistic drug combinations
- Generation of a structured medication safety report

---

# System Architecture

```
                User
                 |
                 |
        Prescription Image
                 |
                 ↓
          Streamlit Frontend
                 |
                 |
              REST API
                 |
                 ↓
          FastAPI Backend
                 |
        -------------------
        |                 |
        ↓                 ↓
 Prescription       Clinical Analysis
 Extraction              Engine
        |                 |
        ↓                 ↓
     Gemini AI      Drug Knowledge Base
                          |
                          ↓
              Interaction & Synergy Analysis
                          |
                          ↓
                  Safety Report
```

---

# Technologies Used

## Frontend

- Streamlit
- Python
- Requests
- Pillow (PIL)

## Backend

- FastAPI
- Python
- Pydantic
- Uvicorn

## AI Integration

- Google Gemini Vision API

Used for extracting structured information from prescription images and converting unstructured prescription data into a structured format.

## Database

The application uses structured pharmacological knowledge tables containing:

- Drug classifications
- Pharmacological classes
- Drug stems
- Exception drugs
- Drug interactions
- Drug synergism information

---

# Project Structure

```
Medicine-Prescription-Checker/

│
├── backend/
│   ├── main.py
│   ├── models.py
│
├── frontend/
│   ├── frontend.py
│
├── data/
│   ├── class_table.csv
│   ├── stem_table.csv
│   ├── interaction_table.csv
│   ├── exp_int_table.csv
│   ├── synergism_table.csv
│
├── requirements.txt
└── README.md
```

---

# How It Works

## 1. Prescription Extraction

The user uploads a prescription image.

The backend processes the image and sends it to Gemini Vision along with a structured extraction prompt.

The model extracts:

- Medication names
- Dosages
- Frequency
- Patient allergies
- Doctor information

The extracted information is converted into structured JSON format for further processing.

---

## 2. Drug Classification

Each extracted medication is mapped to its corresponding pharmacological class.

The classification process follows:

```
Drug Name

      ↓

Normalize Input

      ↓

Check Exception Drug Table

      ↓

Check Drug Stem Table

      ↓

Return Class ID
```

The system uses two approaches:

### Exception-Based Matching

Certain drugs cannot be reliably classified through naming patterns. These medicines are stored separately in the exception drug table.

Example:

```
Warfarin → C1
```

---

### Stem-Based Classification

Many medicines share common naming patterns. Drug stems are used to identify their pharmacological class.

Example:

```
Ibuprofen

Stem:
-profen

Class:
NSAID
```

---

# 3. Interaction Detection

The system checks medications using pairwise comparison.

For a prescription containing:

```
Drug A
Drug B
Drug C
```

The system evaluates:

```
Drug A + Drug B

Drug A + Drug C

Drug B + Drug C
```

The analysis checks two types of interactions:

## Drug-Specific Interactions

Specific drug combinations stored in the interaction database.

Example:

```
Drug A + Drug B
```

The system returns:

- Risk level
- Clinical outcome

---

## Class-Level Interactions

Interactions between pharmacological classes.

Example:

```
Class A + Class B
```

This allows detection of possible risks even when a specific drug combination is not present.

---

# 4. Synergy Detection

Not all drug combinations produce negative outcomes.

The system checks the synergism database to identify beneficial drug combinations.

The detected synergy types include:

- Complementary effects
- Additive effects
- Adjunct therapy

The system provides the expected clinical outcome for these combinations.

---

# Example Output

## Input

```
Prescription:

- Drug A
- Drug B
```

## Output

```json
{
    "identified_medications": [
        {
            "drug": "Drug A",
            "class_id": "C1"
        }
    ],

    "interactions": [
        {
            "risk_level": "Major",
            "clinical_outcome": "Possible adverse effect"
        }
    ],

    "synergies": []
}
```

---

# Installation and Setup

## Clone Repository

```bash
git clone https://github.com/yourusername/Medicine-Prescription-Checker.git

cd Medicine-Prescription-Checker
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file:

```
GEMINI_API_KEY=your_api_key_here
```

---

## Run Backend

Navigate to the backend directory:

```bash
cd backend
```

Run:

```bash
uvicorn main:app --reload
```

---

## Run Frontend

Open another terminal:

```bash
cd frontend
```

Run:

```bash
streamlit run frontend.py
```

---

# Future Improvements

Possible extensions include:

- Patient age and weight-based dosage recommendations
- Allergy-based medication warnings
- Patient-specific risk assessment
- MongoDB-based drug knowledge management
- Flutter mobile application
- Doctor dashboard and authentication

---

# Disclaimer

This project is an educational prototype designed to assist with prescription analysis.

It is not intended to replace professional medical advice or clinical decision-making.

---

# Contributors

**Saranya Senthilkumar**  
Computer Science Engineering Student  
- System design and development
- Backend implementation
- Frontend development
- AI integration
- Database integration

**Lakshitha Giribabu**  
Pharmaceutical Sciences Student  
- Pharmacological data collection
- Drug classification research
- Interaction and synergism database preparation
- Domain validation of medication information
