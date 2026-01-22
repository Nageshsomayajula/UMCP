#!/usr/bin/env python3
"""
Example Client Code: How to Use UMCP

This file demonstrates how to use the UMCP framework to assess diabetes risk
for a patient by orchestrating all the components.
"""

import asyncio
from datetime import datetime, timedelta

# Import UMCP components
from fhir_client import FHIRClient
from evidence_client import EvidenceClient
from protocol_service import ProtocolService, ProtocolConfig
from correlation_engine import CorrelationEngine
from agent_orchestrator import LLMAgentOrchestrator
from audit_logger import AuditLogger
from model import (
    FHIRObservation,
    FHIRPatient,
    PatientTrajectory,
    EvidenceRecord,
)


# ============================================================================
# EXAMPLE 1: Simple Patient Risk Assessment
# ============================================================================
async def example_basic_assessment():
    """
    Minimal example: Set up UMCP clients and assess a single patient.
    """
    print("=" * 70)
    print("EXAMPLE 1: Basic Patient Risk Assessment")
    print("=" * 70)

    # Step 1: Initialize UMCP components
    # Configure with your FHIR server and evidence API credentials
    fhir_client = FHIRClient(
        base_url="https://fhir.example.com/r4",
        token="your_fhir_access_token_here",
    )

    evidence_client = EvidenceClient(
        api_url="https://evidence-api.example.com",
        api_key="your_evidence_api_key_here",
    )

    protocol_svc = ProtocolService(
        config=ProtocolConfig(
            version="diabetes_v3.1",
            hba1c_slope_threshold=0.1,
            predx_hba1c_low=5.7,
            predx_hba1c_high=6.4,
        )
    )

    agent_orch = LLMAgentOrchestrator(
        model="gpt-4",
        api_key="your_openai_api_key_here",
    )

    audit_log = AuditLogger(log_file="umcp_audit.log")

    # Step 2: Fetch patient data
    patient_id = "patient-12345"
    print(f"\n✓ Fetching patient data for {patient_id}...")
    patient = await fhir_client.get_patient(patient_id)
    print(f"  Patient: {patient.id}, DOB: {patient.birthDate}")

    # Step 3: Build patient trajectory (HbA1c, BMI, glucose trends)
    print(f"\n✓ Building longitudinal trajectory...")
    trajectory = await fhir_client.build_trajectory(patient_id)
    print(f"  HbA1c observations: {len(trajectory.hba1c_trend)}")
    print(f"  BMI observations: {len(trajectory.bmi_trend)}")
    print(f"  Active medications: {trajectory.meds}")

    # Step 4: Fetch and weight evidence
    print(f"\n✓ Retrieving diabetes evidence...")
    evidence_set = await evidence_client.get_all_diabetes_evidence()
    print(f"  Total evidence records: {len(evidence_set)}")

    for evidence in evidence_set:
        evidence.weight = protocol_svc.compute_evidence_weight(evidence, trajectory)

    # Step 5: Compute clinical signal using correlation engine
    print(f"\n✓ Computing clinical signal...")
    engine = CorrelationEngine(protocol_svc)
    signal = engine.compute_signal(trajectory, evidence_set)
    print(f"  Risk Level: {signal.risk_level.upper()}")
    print(f"  Confidence: {signal.confidence:.2%}")
    print(f"  Drivers: {', '.join(signal.drivers)}")
    print(f"  Recommendation: {signal.recommendation_type}")

    # Step 6: Dispatch safe LLM agent for contextual reasoning
    print(f"\n✓ Dispatching LLM agent for clinical reasoning...")
    agent_outputs = await agent_orch.generate_all_outputs(
        signal, evidence_set, patient.birthDate or "1980-01-01"
    )
    print(f"  Agents triggered: {list(agent_outputs.keys())}")
    for agent_name, output in agent_outputs.items():
        print(f"    - {agent_name}: {output[:100]}...")

    # Step 7: Audit logging
    await audit_log.log_event(
        "patient_assessment_complete",
        {
            "patient_id": patient_id,
            "risk_level": signal.risk_level,
            "confidence": signal.confidence,
        },
    )

    return {
        "patient_id": patient_id,
        "signal": signal,
        "agent_outputs": agent_outputs,
        "evidence_citations": signal.evidence_citations,
    }


# ============================================================================
# EXAMPLE 2: Batch Assessment for Multiple Patients
# ============================================================================
async def example_batch_assessment(patient_ids: list[str]):
    """
    Process multiple patients efficiently using async/await.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Batch Patient Assessment")
    print("=" * 70)

    # Initialize clients (same as Example 1)
    fhir_client = FHIRClient(
        base_url="https://fhir.example.com/r4",
        token="your_fhir_access_token_here",
    )

    protocol_svc = ProtocolService()
    audit_log = AuditLogger(log_file="umcp_audit.log")

    async def assess_patient(patient_id: str):
        """Helper coroutine to assess a single patient."""
        try:
            print(f"\n  Processing {patient_id}...")
            trajectory = await fhir_client.build_trajectory(patient_id)
            engine = CorrelationEngine(protocol_svc)
            evidence_set = []  # In production: fetch from evidence_client
            signal = engine.compute_signal(trajectory, evidence_set)
            
            await audit_log.log_event("patient_processed", {"patient_id": patient_id})
            return {"patient_id": patient_id, "risk_level": signal.risk_level}
        except Exception as e:
            print(f"  ✗ Error processing {patient_id}: {e}")
            return None

    # Process all patients concurrently
    print(f"\n✓ Assessing {len(patient_ids)} patients concurrently...")
    results = await asyncio.gather(
        *[assess_patient(pid) for pid in patient_ids],
        return_exceptions=False,
    )

    # Filter out errors and summarize
    valid_results = [r for r in results if r is not None]
    risk_counts = {}
    for result in valid_results:
        risk = result["risk_level"]
        risk_counts[risk] = risk_counts.get(risk, 0) + 1

    print(f"\n✓ Batch complete. Summary:")
    print(f"  Total processed: {len(valid_results)} / {len(patient_ids)}")
    print(f"  Risk distribution: {risk_counts}")

    return valid_results


# ============================================================================
# EXAMPLE 3: Custom Protocol Configuration
# ============================================================================
async def example_custom_protocol():
    """
    Use a custom protocol configuration (e.g., for research or special populations).
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Custom Protocol Configuration")
    print("=" * 70)

    # Define a custom protocol (e.g., for South Asian population)
    custom_config = ProtocolConfig(
        version="diabetes_v3.1_south_asian",
        hba1c_slope_threshold=0.08,  # Tighter threshold for this population
        predx_hba1c_low=5.5,
        predx_hba1c_high=6.2,
        evidence_weight_rules={
            "RCT": 1.0,
            "cohort": 0.8,
            "meta-analysis": 0.95,
        },
        population_match_weights={
            "age": 0.3,
            "ethnicity": 0.6,  # Increased weight for ethnicity
            "comorbidity": 0.1,
        },
    )

    protocol_svc = ProtocolService(config=custom_config)

    # Create synthetic patient trajectory for demonstration
    now = datetime.now()
    hba1c_trend = [
        FHIRObservation(
            code="4548-4",
            value=5.9,
            effectiveDateTime=now - timedelta(days=365),
            unit="%",
        ),
        FHIRObservation(
            code="4548-4",
            value=6.1,
            effectiveDateTime=now - timedelta(days=180),
            unit="%",
        ),
        FHIRObservation(
            code="4548-4",
            value=6.3,
            effectiveDateTime=now,
            unit="%",
        ),
    ]

    trajectory = PatientTrajectory(
        patient_id="demo-patient",
        hba1c_trend=hba1c_trend,
        bmi_trend=[],
        glucose_trend=[],
        meds=[],
        family_history_t2d=True,
    )

    # Evaluate HbA1c trend
    slope, is_rising = protocol_svc.evaluate_hba1c_trend(trajectory)
    print(f"\n✓ HbA1c Analysis:")
    print(f"  Trend slope: {slope:.3f}% per year")
    print(f"  Exceeds threshold ({protocol_svc.config.hba1c_slope_threshold}): {is_rising}")
    print(f"  Protocol version: {protocol_svc.config.version}")

    return protocol_svc


# ============================================================================
# EXAMPLE 4: Evidence-Driven Decision Making
# ============================================================================
async def example_evidence_analysis():
    """
    Demonstrate how evidence records influence risk scoring.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Evidence-Driven Decision Making")
    print("=" * 70)

    protocol_svc = ProtocolService()

    # Create synthetic evidence records
    evidence_records = [
        EvidenceRecord(
            pmid="12345678",
            study_type="RCT",
            population={"age_min": 40, "ethnicity": ["South Asian"]},
            risk_factor="BMI > 30",
            hazard_ratio=2.5,
            ci_lower=1.8,
            ci_upper=3.2,
            publication_year=2023,
        ),
        EvidenceRecord(
            pmid="87654321",
            study_type="cohort",
            population={"age_min": 35},
            risk_factor="Family history of T2D",
            hazard_ratio=1.8,
            ci_lower=1.5,
            ci_upper=2.1,
            publication_year=2022,
        ),
    ]

    # Create synthetic trajectory
    trajectory = PatientTrajectory(
        patient_id="demo",
        hba1c_trend=[],
        bmi_trend=[],
        glucose_trend=[],
        meds=[],
        family_history_t2d=True,
    )

    print(f"\n✓ Evidence Analysis:")
    print(f"  Total evidence records: {len(evidence_records)}")

    for evidence in evidence_records:
        weight = protocol_svc.compute_evidence_weight(evidence, trajectory)
        print(f"\n  Study: PMID {evidence.pmid}")
        print(f"    Type: {evidence.study_type}")
        print(f"    Risk Factor: {evidence.risk_factor}")
        print(f"    Hazard Ratio: {evidence.hazard_ratio:.2f} (95% CI: {evidence.ci_lower:.2f}–{evidence.ci_upper:.2f})")
        print(f"    Published: {evidence.publication_year}")
        print(f"    Computed Weight: {weight:.3f}")

    return evidence_records


# ============================================================================
# EXAMPLE 5: Error Handling and Resilience
# ============================================================================
async def example_error_handling():
    """
    Demonstrate proper error handling when external APIs fail.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Error Handling and Resilience")
    print("=" * 70)

    fhir_client = FHIRClient(
        base_url="https://fhir.example.com/r4",
        token="invalid_token",  # Intentionally invalid
    )

    patient_id = "patient-xyz"

    try:
        print(f"\n✓ Attempting to fetch patient {patient_id}...")
        patient = await fhir_client.get_patient(patient_id)
        print(f"  Success: {patient.id}")
    except Exception as e:
        print(f"  ✗ FHIR fetch failed: {type(e).__name__}: {e}")
        print(f"  → Fallback: Using cached patient data or degraded assessment")

    try:
        print(f"\n✓ Attempting to build trajectory...")
        trajectory = await fhir_client.build_trajectory(patient_id)
    except Exception as e:
        print(f"  ✗ Trajectory build failed: {type(e).__name__}: {e}")
        print(f"  → Fallback: Proceeding with minimal data")

    # In production: gracefully degrade, log, and alert
    print(f"\n✓ Best practices:")
    print(f"  - Catch specific exceptions (httpx.HTTPStatusError, etc.)")
    print(f"  - Implement retry logic with exponential backoff")
    print(f"  - Log all errors and fallback actions to audit trail")
    print(f"  - Notify clinician if assessment cannot be completed")


# ============================================================================
# MAIN: Run Examples
# ============================================================================
async def main():
    """
    Execute all examples.
    """
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "UMCP Client Usage Examples" + " " * 28 + "║")
    print("╚" + "=" * 68 + "╝")

    try:
        # Uncomment examples to run (comment out if APIs not available)
        # result1 = await example_basic_assessment()
        # print(f"\n✓ Basic assessment result: {result1}")

        # results2 = await example_batch_assessment(["pat-1", "pat-2", "pat-3"])
        # print(f"\n✓ Batch results: {results2}")

        protocol = await example_custom_protocol()
        print(f"\n✓ Custom protocol configured successfully")

        evidence = await example_evidence_analysis()
        print(f"\n✓ Evidence analysis complete")

        await example_error_handling()
        print(f"\n✓ Error handling examples demonstrated")

    except Exception as e:
        print(f"\n✗ Error during example execution: {e}")

    print("\n" + "=" * 70)
    print("Examples Complete")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
