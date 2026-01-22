import httpx
from typing import Dict, Any
from models import ClinicalSignal, AgentContext, EvidenceRecord
from datetime import datetime

class LLMAgentOrchestrator:
    def __init__(self, llm_gateway_url: str, api_key: str):
        self.url = llm_gateway_url
        self.headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    def _build_agent_context(self, signal: ClinicalSignal, evidence_set: List[EvidenceRecord], patient_age: int) -> AgentContext:
        # Age binning for privacy
        if patient_age < 30: age_bin = "<30"
        elif patient_age < 50: age_bin = "30-49"
        elif patient_age < 65: age_bin = "50-64"
        else: age_bin = "65+"

        # Filter only *relevant* evidence (cited or high-weight)
        relevant_ev = [
            ev for ev in evidence_set 
            if ev.pmid in signal.evidence_citations or ev.weight > 0.7
        ]

        return AgentContext(
            signal=signal,
            protocol_version="diabetes_v3.1",
            patient_age_bin=age_bin,
            relevant_evidence=relevant_ev,
            uncertainty_note="Evidence based on population studies; individual response may vary."
        )

    async def call_agent(self, agent_type: str, context: AgentContext) -> Dict[str, Any]:
        payload = {
            "agent": agent_type,
            "context": context.dict(exclude={"relevant_evidence": {"__all__": {"pmid", "hazard_ratio", "ci_lower", "ci_upper"}}}),  # redact sensitive stats
            "timestamp": datetime.utcnow().isoformat()
        }
        async with httpx.AsyncClient() as client:
            r = await client.post(f"{self.url}/agents/dispatch", json=payload, headers=self.headers)
            r.raise_for_status()
            return r.json()

    async def generate_all_outputs(self, signal: ClinicalSignal, evidence_set: List[EvidenceRecord], patient_dob: str) -> Dict[str, Any]:
        from datetime import date
        age = date.today().year - int(patient_dob[:4])
        ctx = self._build_agent_context(signal, evidence_set, age)

        outputs = {}
        for agent in ["diagnostic", "patient", "clinician"]:
            try:
                resp = await self.call_agent(agent, ctx)
                outputs[agent] = resp
            except Exception as e:
                outputs[agent] = {"error": str(e)}
        return outputs