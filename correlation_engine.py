from models import PatientTrajectory, EvidenceRecord, ClinicalSignal, ProtocolConfig
from protocol_service import ProtocolService
from typing import List, Dict, Any
import statistics

class CorrelationEngine:
    def __init__(self, protocol_svc: ProtocolService):
        self.protocol = protocol_svc

    def compute_signal(self, traj: PatientTrajectory, evidence_set: List[EvidenceRecord]) -> ClinicalSignal:
        drivers = []
        citations = []
        confidence_factors = []

        # 1. HbA1c trend analysis
        slope, significant_slope = self.protocol.evaluate_hba1c_trend(traj)
        if significant_slope and slope > 0:
            drivers.append("HbA1c_trend")
            confidence_factors.append(0.8)
            # Find supporting evidence
            for ev in evidence_set:
                if "HbA1c trajectory" in ev.risk_factor and ev.hazard_ratio > 1.0:
                    citations.append(ev.pmid)
                    ev.weight = self.protocol.compute_evidence_weight(ev, traj)
                    confidence_factors.append(min(ev.weight, 1.0))

        # 2. BMI trajectory
        if traj.bmi_trend:
            recent_bmi = traj.bmi_trend[-1].value
            if recent_bmi >= 30:
                drivers.append("BMI")
                confidence_factors.append(0.7)
                for ev in evidence_set:
                    if "obesity" in ev.risk_factor.lower() and "BMI" in ev.risk_factor:
                        citations.append(ev.pmid)

        # 3. Family history
        if traj.family_history_t2d:
            drivers.append("family_history")
            confidence_factors.append(0.6)

        # 4. High-risk meds
        high_risk_meds = {"prednisone", "olanzapine", "clozapine"}
        med_risk = set(traj.meds) & high_risk_meds
        if med_risk:
            drivers.append("medication")
            confidence_factors.append(0.5)

        # Compute aggregate confidence
        if not confidence_factors:
            return ClinicalSignal(
                risk_level="low", drivers=[], confidence=0.0, evidence_citations=[], recommendation_type="monitor"
            )

        avg_conf = min(0.95, sum(confidence_factors) / len(confidence_factors))
        
        # Risk level logic
        if avg_conf >= 0.8 or len(drivers) >= 3:
            risk_level = "high"
            rec_type = "clinician_review"
        elif avg_conf >= 0.6 or len(drivers) >= 2:
            risk_level = "elevated"
            rec_type = "lifestyle"
        else:
            risk_level = "low"
            rec_type = "monitor"

        return ClinicalSignal(
            risk_level=risk_level,
            drivers=drivers,
            confidence=round(avg_conf, 2),
            evidence_citations=list(set(citations)),
            recommendation_type=rec_type
        )