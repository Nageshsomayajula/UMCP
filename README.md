

# UMCP — Universal Medical Context Protocol

Python-based, layered framework to operationalize clinical intelligence.

## Overview
UMCP ingests clinical data, enriches it with structured evidence, evaluates risk using a protocol, identifies trends, and safely dispatches LLM agents with curated context.

## Architecture (modules)
- **fhir_client.py** — FHIR data ingestion (Observation, Patient, Medication)  
- **evidence_client.py** — Evidence KG API (structured risk factors)  
- **protocol_service.py** — Diabetes risk protocol (v3.1)  
- **correlation_engine.py** — Trend and pattern matching  
- **agent_orchestrator.py** — Safe LLM agent dispatch with context curation

## Installation
1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate   # macOS / Linux
venv\Scripts\activate      # Windows
```
2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage
1. Configure FHIR and Evidence API credentials in config.yaml.
2. Run ingestion:
```bash
python fhir_client.py
```
3. Enrich data and compute risk:
```bash
python evidence_client.py
python protocol_service.py
```
4. Detect trends and dispatch agents:
```bash
python correlation_engine.py
python agent_orchestrator.py
```

## Diabetes Risk Scoring — Formula
A simple interpretable risk score combining weighted features from FHIR observations and Evidence KG:

Let:
- BMI = body mass index
- Age = patient age (years)
- HbA1c = latest HbA1c (%) 
- FH = family history flag (1 if positive, 0 if negative)
- HTN = hypertension flag (1 if present, 0 if absent)
- RF_i = evidence-derived risk factor i (normalized 0–1) with weight w_i

Score S (normalized 0–100):
```
Raw = w_age * norm_age(Age) + w_bmi * norm_bmi(BMI) + w_hba1c * norm_hba1c(HbA1c)
      + w_fh * FH + w_htn * HTN + sum_i w_i * RF_i

S = 100 * (Raw / Raw_max)
```
Example normalization and weights (defaults):
- norm_age(Age) = (Age - 20) / (80 - 20)
- norm_bmi(BMI) = (BMI - 15) / (45 - 15)
- norm_hba1c(HbA1c) = (HbA1c - 4.0) / (14.0 - 4.0)
- w_age = 0.2, w_bmi = 0.25, w_hba1c = 0.3, w_fh = 0.1, w_htn = 0.1
- Raw_max = sum of weights (1.0) — adjust if adding RF_i weights

Risk bands:
- 0–20: Low
- 21–50: Moderate
- 51–75: High
- 76–100: Very High

## Example (Python snippet)
```python
def normalize(x, lo, hi):
    return max(0, min(1, (x - lo) / (hi - lo)))

def diabetes_score(age, bmi, hba1c, fh, htn, rf_weights):
    w = {'age':0.2,'bmi':0.25,'hba1c':0.3,'fh':0.1,'htn':0.1}
    raw = (w['age']*normalize(age,20,80)
           + w['bmi']*normalize(bmi,15,45)
           + w['hba1c']*normalize(hba1c,4.0,14.0)
           + w['fh']*fh + w['htn']*htn)
    raw += sum(rf_weights)  # ensure rf_weights normalized to sum <= 0.1 if used
    return 100 * raw  # assuming weights sum to 1
```

## Development notes
- Keep evidence-derived weights configurable and auditable.
- Version protocol_service per protocol (e.g., v3.1).
- Ensure agent_orchestrator enforces context size limits and safe-tooling constraints.

## License
 

 