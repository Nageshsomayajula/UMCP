import httpx
from typing import List
from models import FHIRObservation, FHIRPatient, PatientTrajectory

class FHIRClient:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {token}", "Accept": "application/fhir+json"}

    async def get_patient(self, patient_id: str) -> FHIRPatient:
        async with httpx.AsyncClient() as client:
            r = await client.get(f"{self.base_url}/Patient/{patient_id}", headers=self.headers)
            r.raise_for_status()
            return FHIRPatient(**r.json())

    async def get_observations(self, patient_id: str, loinc_codes: List[str]) -> List[FHIRObservation]:
        codes_param = ",".join(loinc_codes)
        url = f"{self.base_url}/Observation?subject=Patient/{patient_id}&code={codes_param}&_sort=date"
        async with httpx.AsyncClient() as client:
            r = await client.get(url, headers=self.headers)
            r.raise_for_status()
            bundle = r.json()
            return [FHIRObservation(**entry["resource"]) for entry in bundle.get("entry", [])]

    async def get_medications(self, patient_id: str) -> List[str]:
        # Simplified: return generic drug names
        url = f"{self.base_url}/MedicationRequest?subject=Patient/{patient_id}&status=active"
        async with httpx.AsyncClient() as client:
            r = await client.get(url, headers=self.headers)
            r.raise_for_status()
            bundle = r.json()
            meds = []
            for entry in bundle.get("entry", []):
                res = entry["resource"]
                if "medicationCodeableConcept" in res:
                    coding = res["medicationCodeableConcept"].get("coding", [])
                    if coding:
                        meds.append(coding[0].get("display", "").lower())
            return meds

    async def build_trajectory(self, patient_id: str) -> PatientTrajectory:
        loinc_hba1c = ["4548-4"]
        loinc_glucose = ["20569-1", "15074-8"]  # fasting, random
        loinc_bmi = ["39156-5"]
        loinc_bp = ["8480-6", "8462-4"]  # systolic, diastolic

        ops = await self.get_observations(patient_id, loinc_hba1c + loinc_glucose + loinc_bmi + loinc_bp)
        meds = await self.get_medications(patient_id)
        patient = await self.get_patient(patient_id)

        # Extract trends
        hba1c = [op for op in ops if op.code in loinc_hba1c]
        glucose = [op for op in ops if op.code in loinc_glucose]
        bmi = [op for op in ops if op.code in loinc_bmi]

        # Family history (assume in extension)
        fhx = patient.extensions.get("family-history", {}).get("diabetes_type2", False)

        return PatientTrajectory(
            patient_id=patient_id,
            hba1c_trend=sorted(hba1c, key=lambda x: x.effectiveDateTime),
            glucose_trend=sorted(glucose, key=lambda x: x.effectiveDateTime),
            bmi_trend=sorted(bmi, key=lambda x: x.effectiveDateTime),
            meds=meds,
            family_history_t2d=fhx
        )