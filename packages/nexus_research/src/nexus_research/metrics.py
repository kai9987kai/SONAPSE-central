"""Typed scientific metric classification and valid comparison guards."""

from __future__ import annotations

from enum import Enum
from typing import Dict


class MetricClass(str, Enum):
    OUTCOME_METRIC = "outcome_metric"
    TRAINING_METRIC = "training_metric"
    EVALUATION_METRIC = "evaluation_metric"
    STRUCTURAL_METRIC = "structural_metric"
    RESOURCE_METRIC = "resource_metric"
    EXPERIMENTAL_CONFIGURATION = "experimental_configuration"
    IDENTIFIER = "identifier"
    RANDOM_SEED = "random_seed"
    DIAGNOSTIC_METRIC = "diagnostic_metric"
    SOFTWARE_TEST_METRIC = "software_test_metric"
    SCHEMA_METADATA = "schema_metadata"
    UNKNOWN = "unknown"


_EXACT_MAP: Dict[str, MetricClass] = {
    "seed": MetricClass.RANDOM_SEED,
    "random_seed": MetricClass.RANDOM_SEED,
    "steps": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "epochs": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "nodes": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "diagnostic_interval": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "perturb_interval": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "total_experiments": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "probe_count": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "distractors_per_probe": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "corpus_rows_considered": MetricClass.EXPERIMENTAL_CONFIGURATION,
    "pytest_passed": MetricClass.SOFTWARE_TEST_METRIC,
    "pytest_failed": MetricClass.SOFTWARE_TEST_METRIC,
    "console_errors": MetricClass.SOFTWARE_TEST_METRIC,
    "canvas_count": MetricClass.SOFTWARE_TEST_METRIC,
    "svg_count": MetricClass.SOFTWARE_TEST_METRIC,
    "has_research_bridge": MetricClass.SOFTWARE_TEST_METRIC,
    "elapsed_seconds": MetricClass.RESOURCE_METRIC,
    "duration_seconds": MetricClass.RESOURCE_METRIC,
    "throughput_samples_sec": MetricClass.RESOURCE_METRIC,
    "peak_memory_mb": MetricClass.RESOURCE_METRIC,
    "checkpoint_size_bytes": MetricClass.RESOURCE_METRIC,
    "connection_density": MetricClass.STRUCTURAL_METRIC,
    "synapse_count": MetricClass.STRUCTURAL_METRIC,
    "neuron_count": MetricClass.STRUCTURAL_METRIC,
    "active_neuron_count": MetricClass.STRUCTURAL_METRIC,
    "parameter_count": MetricClass.STRUCTURAL_METRIC,
    "ei_balance": MetricClass.STRUCTURAL_METRIC,
    "row_count": MetricClass.STRUCTURAL_METRIC,
    "col_count": MetricClass.STRUCTURAL_METRIC,
}

_SCIENTIFIC_SUBSTRINGS = (
    "accuracy", "acc", "loss", "error", "retention", "stability", "reward",
    "fitness", "score", "f1", "auc", "precision", "recall", "perplexity",
    "entropy", "forgetting", "mse", "mae", "rmse", "bleu", "rouge",
)

_CONFIG_OR_ID_SUBSTRINGS = (
    "seed", "world_id", "run_id", "exp_id", "interval", "batch_size",
    "num_experts", "hidden_dim", "input_dim", "minimum", "maximum", "schema",
    "version", "port", "pid", "count_limit",
)


def classify_metric(name: str) -> MetricClass:
    low = name.lower().split(".")[-1]
    if low in _EXACT_MAP:
        return _EXACT_MAP[low]
    if any(k in low for k in _CONFIG_OR_ID_SUBSTRINGS):
        return MetricClass.EXPERIMENTAL_CONFIGURATION
    if "train_" in low and "loss" in low:
        return MetricClass.TRAINING_METRIC
    if "val_" in low or "test_" in low:
        return MetricClass.EVALUATION_METRIC
    if any(k in low for k in _SCIENTIFIC_SUBSTRINGS):
        return MetricClass.OUTCOME_METRIC
    if "step" in low or "epoch" in low or "index" in low:
        return MetricClass.IDENTIFIER
    return MetricClass.UNKNOWN


def is_scientific_outcome(name: str) -> bool:
    cls = classify_metric(name)
    return cls in (
        MetricClass.OUTCOME_METRIC,
        MetricClass.TRAINING_METRIC,
        MetricClass.EVALUATION_METRIC,
        MetricClass.STRUCTURAL_METRIC,
    )
