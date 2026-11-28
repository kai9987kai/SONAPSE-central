"""Statistical analysis, failure intelligence, hypothesis engine, and cross-programme synthesis."""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

import numpy as np
from scipy import stats

from nexus_research.config import NexusConfig
from nexus_research.schemas import (
    ExperimentManifest,
    ExperimentStatus,
    HypothesisRecord,
    MechanismRecord,
    Programme,
)
from nexus_research.storage import NexusStore


class AnalysisEngine:
    """Evidence-driven scientific analysis and hypothesis generation."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store

    @staticmethod
    def _cohens_d(a: List[float], b: List[float]) -> Optional[float]:
        if len(a) < 2 or len(b) < 2:
            return None
        na, nb = np.array(a, dtype=float), np.array(b, dtype=float)
        va, vb = np.var(na, ddof=1), np.var(nb, ddof=1)
        pooled = np.sqrt(((len(na) - 1) * va + (len(nb) - 1) * vb) / (len(na) + len(nb) - 2))
        if pooled == 0:
            return 0.0
        return float((np.mean(na) - np.mean(nb)) / pooled)

    def compare_groups(
        self,
        group_a: List[ExperimentManifest],
        group_b: List[ExperimentManifest],
        metric_name: str,
    ) -> Dict[str, Any]:
        """Compare two groups only if metric definitions are compatible."""
        defs_a = {e.metric_definitions.get(metric_name, "") for e in group_a if metric_name in e.evaluation_metrics}
        defs_b = {e.metric_definitions.get(metric_name, "") for e in group_b if metric_name in e.evaluation_metrics}
        if defs_a and defs_b and defs_a != defs_b:
            return {
                "comparable": False,
                "reason": f"Incompatible metric definitions for `{metric_name}`: {defs_a} vs {defs_b}",
            }

        vals_a = [e.evaluation_metrics[metric_name] for e in group_a if metric_name in e.evaluation_metrics]
        vals_b = [e.evaluation_metrics[metric_name] for e in group_b if metric_name in e.evaluation_metrics]
        if not vals_a or not vals_b:
            return {"comparable": False, "reason": f"Insufficient observations for metric `{metric_name}`."}

        mean_a, mean_b = float(np.mean(vals_a)), float(np.mean(vals_b))
        std_a = float(np.std(vals_a, ddof=1)) if len(vals_a) > 1 else 0.0
        std_b = float(np.std(vals_b, ddof=1)) if len(vals_b) > 1 else 0.0
        p_val: Optional[float] = None
        if len(vals_a) >= 2 and len(vals_b) >= 2:
            _, p = stats.ttest_ind(vals_a, vals_b, equal_var=False)
            p_val = float(p) if np.isfinite(p) else None

        return {
            "comparable": True,
            "metric": metric_name,
            "n_a": len(vals_a),
            "n_b": len(vals_b),
            "mean_a": round(mean_a, 6),
            "std_a": round(std_a, 6),
            "mean_b": round(mean_b, 6),
            "std_b": round(std_b, 6),
            "cohens_d": self._cohens_d(vals_a, vals_b),
            "welch_p_value": p_val,
        }

    def analyse_programme(self, programme: str = "all") -> Dict[str, Any]:
        exps = self.store.list_experiments(programme=programme)
        completed = [e for e in exps if e.status == ExperimentStatus.COMPLETED]
        failed = [e for e in exps if e.status == ExperimentStatus.FAILED]

        from nexus_research.metrics import classify_metric, is_scientific_outcome

        metric_summary: Dict[str, Dict[str, Any]] = {}
        excluded_non_outcome: Dict[str, str] = {}
        all_metrics: Dict[str, List[float]] = {}
        for e in completed:
            for k, v in e.evaluation_metrics.items():
                if is_scientific_outcome(k):
                    all_metrics.setdefault(k, []).append(float(v))
                else:
                    excluded_non_outcome[k] = classify_metric(k).value

        for m, vals in all_metrics.items():
            arr = np.array(vals, dtype=float)
            ci95: Optional[List[float]] = None
            if len(arr) >= 2:
                sem = float(stats.sem(arr))
                if sem > 0:
                    lo, hi = stats.t.interval(0.95, df=len(arr) - 1, loc=float(np.mean(arr)), scale=sem)
                    ci95 = [round(float(lo), 6), round(float(hi), 6)]
            metric_summary[m] = {
                "metric_class": classify_metric(m).value,
                "n": len(arr),
                "mean": round(float(np.mean(arr)), 6),
                "std": round(float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0, 6),
                "min": round(float(np.min(arr)), 6),
                "max": round(float(np.max(arr)), 6),
                "ci95": ci95,
            }

        failures = self.store.list_failures()
        failure_counts: Dict[str, int] = {}
        for f in failures:
            failure_counts[f.failure_type] = failure_counts.get(f.failure_type, 0) + 1

        return {
            "programme": programme,
            "total_experiments": len(exps),
            "completed": len(completed),
            "failed": len(failed),
            "metrics": metric_summary,
            "excluded_non_outcome_keys": excluded_non_outcome,
            "failure_summary": failure_counts,
        }

    def generate_hypotheses(self) -> List[HypothesisRecord]:
        sonapse_exps = self.store.list_experiments(programme=Programme.SONAPSE.value)
        supermix_exps = self.store.list_experiments(programme=Programme.SUPERMIX.value)
        failures = self.store.list_failures()

        generated: List[HypothesisRecord] = []

        if sonapse_exps:
            sup = [e.experiment_id for e in sonapse_exps if e.status == ExperimentStatus.COMPLETED]
            neg = [e.experiment_id for e in sonapse_exps if e.status == ExperimentStatus.FAILED]
            h1 = HypothesisRecord(
                hypothesis_id="hyp_sonapse_dual_soma_homeostasis",
                programme=Programme.SONAPSE,
                title="Dual-soma dendritic integration with homeostatic scaling stabilises connectome retention",
                statement=(
                    "Enabling dual-soma dendritic state integration alongside periodic synaptic pruning and "
                    "homeostatic firing-rate scaling maintains connectome stability while improving associative recall."
                ),
                supporting_experiment_ids=sup[:10],
                contradictory_experiment_ids=neg[:10],
                confidence="preliminary" if len(sup) < 5 else "moderate",
                proposed_test_protocol="Ablation comparing enable_dual_soma=True vs False across >=5 matched random seeds.",
            )
            self.store.upsert_hypothesis(h1)
            generated.append(h1)

        if supermix_exps:
            sup = [e.experiment_id for e in supermix_exps if e.status == ExperimentStatus.COMPLETED]
            neg = [e.experiment_id for e in supermix_exps if e.status == ExperimentStatus.FAILED]
            h2 = HypothesisRecord(
                hypothesis_id="hyp_supermix_router_entropy",
                programme=Programme.SUPERMIX,
                title="Balanced MoE expert utilisation correlates with lower validation loss",
                statement=(
                    "Maintaining normalised expert utilisation entropy above 0.7 prevents specialist routing collapse "
                    "and reduces validation loss variance across seeds."
                ),
                supporting_experiment_ids=sup[:10],
                contradictory_experiment_ids=neg[:10],
                confidence="preliminary" if len(sup) < 5 else "moderate",
                proposed_test_protocol="Controlled sweep of router load-balancing regularisation across held-out splits.",
            )
            self.store.upsert_hypothesis(h2)
            generated.append(h2)

        if sonapse_exps and supermix_exps:
            h3 = HypothesisRecord(
                hypothesis_id=f"hyp_cross_homeostatic_moe_{uuid.uuid4().hex[:6]}",
                programme=Programme.CROSS_RESEARCH,
                title="Homeostatic synaptic regulation as a continual-learning regulariser for MoE specialists",
                statement=(
                    "Applying SONAPSE-style homeostatic activity regulation to SUPERMIX specialist routers may reduce "
                    "catastrophic forgetting and routing collapse without increasing active parameter count."
                ),
                supporting_experiment_ids=[e.experiment_id for e in (sonapse_exps[:3] + supermix_exps[:3])],
                contradictory_experiment_ids=[f.experiment_id for f in failures[:3]],
                confidence="exploratory",
                proposed_test_protocol="Controlled cross-programme benchmark comparing standard AdamW MoE vs homeostatic router.",
            )
            self.store.upsert_hypothesis(h3)
            generated.append(h3)

        return generated

    def synthesize_cross_research(self) -> Dict[str, Any]:
        sonapse_stats = self.analyse_programme(Programme.SONAPSE.value)
        supermix_stats = self.analyse_programme(Programme.SUPERMIX.value)
        mechs = self.store.list_mechanisms()
        hyps = self.store.list_hypotheses()

        return {
            "sonapse_summary": sonapse_stats,
            "supermix_summary": supermix_stats,
            "registered_mechanisms": len(mechs),
            "hypotheses_count": len(hyps),
            "omnis_prime_readiness": {
                "validated_sonapse_mechanisms": [m.name for m in mechs if m.programme == Programme.SONAPSE],
                "validated_supermix_mechanisms": [m.name for m in mechs if m.programme == Programme.SUPERMIX],
                "shared_mechanisms": [m.name for m in mechs if m.programme == Programme.SHARED],
                "future_evidence_banks": [
                    "GENESIS-EVIDENCE",
                    "MNEMOS-EVIDENCE",
                    "AEGIS-EVIDENCE",
                    "BIOS-EVIDENCE",
                    "SIGNAL-EVIDENCE",
                    "MECHANICA-EVIDENCE",
                ],
                "caution": "Do not combine mechanisms without controlled additive/antagonistic ablation experiments.",
            },
        }
