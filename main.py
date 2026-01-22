# main.py
import asyncio
from fhir_client import FHIRClient
from evidence_client import EvidenceClient
from protocol_service import ProtocolService
from correlation_engine import CorrelationEngine
from agent_orchestrator import LLMAgentOrchestrator
from audit_logger import AuditLogger
from models import PatientTrajectory

async def run_diabetes_risk_assessment(
    patient_id: str,
    fhir_client: FHIRClient,
    evidence_client: EvidenceClient,
    protocol_svc: ProtocolService,
    agent_orch: LLMAgentOrchestrator,
    audit_log: AuditLogger
):
    # 1. Ingest longitudinal data
    traj: PatientTrajectory = await fhir_client.build_trajectory(patient_id)
    await audit_log.log_event("data_ingest", {"patient_id": patient_id, "n_observations": len(traj.hba1c_trend)})

    # 2. Fetch & weight evidence
    evidence_set = await evidence_client.get_all_diabetes_evidence()
    for ev in evidence_set:
        ev.weight = protocol_svc.compute_evidence_weight(ev, traj)
    await audit_log.log_event("evidence_retrieval", {"n_records": len(evidence_set)})

    # 3. Correlate → Signal
    engine = CorrelationEngine(protocol_svc)
    signal = engine.compute_signal(traj, evidence_set)
    await audit_log.log_event("signal_generated", signal.dict())

    # 4. Agent reasoning (safe context only)
    patient = await fhir_client.get_patient(patient_id)
    dob = patient.birthDate or "1980-01-01"
    agent_outputs = await agent_orch.generate_all_outputs(signal, evidence_set, dob)
    await audit_log.log_event("agent_dispatch", {"agents_triggered": list(agent_outputs.keys())})

    # 5. FHIR Output Integration (examples)
    # - Clinician alert → DiagnosticReport
    # - Patient insight → CarePlan activity
    # (In prod: POST to FHIR server)

    return {
        "patient_id": patient_id,
        "signal": signal,
        "agent_outputs": agent_outputs,
        "evidence_citations": signal.evidence_citations
    }

# ------------------------------
# Example usage (simulate)
# ------------------------------
if __name__ == "__main__":
    async def demo():
        # Mock configs (in prod: load from env/secrets)
        fhir = FHIRClient("https://fhir.example.org", "fake-token")
        evidence = EvidenceClient("https://kg.medical.ai", "evidence-key")
        protocol = ProtocolService()
        agents = LLMAgentOrchestrator("https://llm-gateway.internal", "llm-key")
        logger = AuditLogger("https://audit.internal", "audit-key")

        result = await run_diabetes_risk_assessment(
            patient_id="pat-12345",
            fhir_client=fhir,
            evidence_client=evidence,
            protocol_svc=protocol,
            agent_orch=agents,
            audit_log=logger
        )
        print("✅ Risk assessment complete")
        print(f"Risk level: {result['signal'].risk_level}")
        print(f"Recommendation: {result['signal'].recommendation_type}")
        print(f"Clinician summary: {result['agent_outputs']['clinician'].get('summary', 'N/A')}")

    asyncio.run(demo())