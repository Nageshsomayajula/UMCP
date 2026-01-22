# models.py
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

# --- FHIR-derived models ---
class FHIRObservation(BaseModel):
    resourceType: Literal["Observation"] = "Observation"
    code: str  # LOINC code, e.g., "4548-4"
    value: float
    effectiveDateTime: datetime
    unit: str

class FHIRPatient(BaseModel):
    resourceType: Literal["Patient"] = "Patient"
    id: str
    gender: Optional[str]
    birthDate: Optional[str]
    extensions: Dict[str, Any] = Field(default_factory=dict)  # e.g., ethnicity, family history

# --- Evidence models ---
class EvidenceRecord(BaseModel):
    pmid: str
    study_type: Literal["RCT", "cohort", "meta-analysis"]
    population: Dict[str, Any]  # e.g., {"age_min": 40, "ethnicity": ["South Asian"]}
    risk_factor: str  # e.g., "BMI >30"
    hazard_ratio: float
    ci_lower: float
    ci_upper: float
    publication_year: int
    weight: float = 1.0  # computed by Weighter

# --- Protocol models ---
class ProtocolConfig(BaseModel):
    version: str = "diabetes_v3.1"
    hba1c_slope_threshold: float = 0.1  # % per year
    predx_hba1c_low: float = 5.7
    predx_hba1c_high: float = 6.4
    evidence_weight_rules: Dict[str, float] = {"RCT": 1.0, "cohort": 0.7, "meta-analysis": 0.9}
    population_match_weights: Dict[str, float] = {"age": 0.3, "ethnicity": 0.5, "comorbidity": 0.2}

# --- Engine outputs ---
class PatientTrajectory(BaseModel):
    patient_id: str
    hba1c_trend: List[FHIRObservation]
    bmi_trend: List[FHIRObservation]
    glucose_trend: List[FHIRObservation]
    meds: List[str]  # e.g., ["prednisone", "olanzapine"]
    family_history_t2d: bool = False

class ClinicalSignal(BaseModel):
    risk_level: Literal["low", "elevated", "high"]
    drivers: List[str]  # e.g., ["HbA1c_trend", "BMI", "family_history"]
    confidence: float  # 0.0–1.0
    evidence_citations: List[str]  # PMIDs
    recommendation_type: Literal["monitor", "lifestyle", "clinician_review"]

# --- Agent context (safe, no PII) ---
class AgentContext(BaseModel):
    signal: ClinicalSignal
    protocol_version: str
    patient_age_bin: str  # e.g., "40-49", NOT exact DOB
    relevant_evidence: List[EvidenceRecord]
    uncertainty_note: Optional[str] = None