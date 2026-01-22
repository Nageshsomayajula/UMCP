# evidence_client.py
import httpx
from typing import List
from models import EvidenceRecord

class EvidenceClient:
    def __init__(self, kg_url: str, api_key: str):
        self.url = kg_url.rstrip("/")
        self.headers = {"X-API-Key": api_key, "Content-Type": "application/json"}

    async def get_evidence_for_risk_factor(self, risk_factor: str, max_age_years: int = 3) -> List[EvidenceRecord]:
        payload = {
            "risk_factor": risk_factor,
            "topic": "type_2_diabetes",
            "max_publication_year": 2026 - max_age_years  # assuming current year = 2026
        }
        async with httpx.AsyncClient() as client:
            r = await client.post(f"{self.url}/evidence/query", json=payload, headers=self.headers)
            r.raise_for_status()
            return [EvidenceRecord(**rec) for rec in r.json()["results"]]

    async def get_all_diabetes_evidence(self) -> List[EvidenceRecord]:
        async with httpx.AsyncClient() as client:
            r = await client.get(f"{self.url}/evidence?topic=type_2_diabetes", headers=self.headers)
            r.raise_for_status()
            return [EvidenceRecord(**rec) for rec in r.json()]