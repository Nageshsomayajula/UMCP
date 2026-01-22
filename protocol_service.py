# protocol_service.py
from models import ProtocolConfig, EvidenceRecord, PatientTrajectory
from datetime import datetime
from typing import List, Tuple

class ProtocolService:
    def __init__(self, config: ProtocolConfig = None):
        self.config = config or ProtocolConfig()

    def compute_evidence_weight(self, evidence: EvidenceRecord, patient_traj: PatientTrajectory) -> float:
        # Base weight by study type
        base = self.config.evidence_weight_rules.get(evidence.study_type, 0.5)
        # Recency decay: 10% penalty per year older than 2026
        recency = max(0.5, 1.0 - 0.1 * (2025 - evidence.publication_year))
        # Population match (simplified)
        match_score = 1.0
        if evidence.population.get("ethnicity"):
            # Assume patient ethnicity known — match boosts weight
            if "South Asian" in evidence.population["ethnicity"]:
                match_score += 0.2  # higher risk group → stronger signal
        return base * recency * match_score

    def get_risk_patterns(self):
        return {
            "hba1c_slope": self.config.hba1c_slope_threshold,
            "predx_range": (self.config.predx_hba1c_low, self.config.predx_hba1c_high)
        }

    def evaluate_hba1c_trend(self, traj: PatientTrajectory) -> Tuple[float, bool]:
        if len(traj.hba1c_trend) < 2:
            return 0.0, False
        # Linear slope (Δ%/year)
        first = traj.hba1c_trend[0]
        last = traj.hba1c_trend[-1]
        months = (last.effectiveDateTime - first.effectiveDateTime).days / 30.4
        if months < 6:
            return 0.0, False
        slope = (last.value - first.value) / (months / 12)
        return slope, abs(slope) > self.config.hba1c_slope_threshold