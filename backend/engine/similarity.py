from typing import Any, Dict, List, Optional

DEFAULT_WEIGHTS = {
    "equation_similarity": 0.30,
    "update_rule_similarity": 0.25,
    "search_mechanism_similarity": 0.20,
    "operator_similarity": 0.10,
    "parameter_strategy_similarity": 0.10,
    "workflow_similarity": 0.05,
}


def normalize_weights(custom_weights: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    """Normalize custom or default weights so they sum to 1.0."""
    weights = dict(DEFAULT_WEIGHTS)
    if custom_weights:
        for k, v in custom_weights.items():
            if k in weights and isinstance(v, (int, float)) and v >= 0:
                weights[k] = float(v)
    total = sum(weights.values())
    if total <= 0:
        return dict(DEFAULT_WEIGHTS)
    return {k: round(v / total, 4) for k, v in weights.items()}


def calculate_similarity(
    comparison: Dict[str, Any],
    extraction_status_a: str = "complete",
    extraction_status_b: str = "complete",
    custom_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Calculate transparent weighted overall similarity and confidence score.
    Reduces confidence and records warnings when extraction is incomplete.
    """
    weights = normalize_weights(custom_weights)
    core = comparison.get("core_scores", {})

    weighted_score = (
        core.get("equation_similarity", 0.0) * weights["equation_similarity"]
        + core.get("update_rule_similarity", 0.0) * weights["update_rule_similarity"]
        + core.get("search_mechanism_similarity", 0.0) * weights["search_mechanism_similarity"]
        + core.get("operator_similarity", 0.0) * weights["operator_similarity"]
        + core.get("parameter_strategy_similarity", 0.0) * weights["parameter_strategy_similarity"]
        + core.get("workflow_similarity", 0.0) * weights["workflow_similarity"]
    )
    overall_similarity = round(max(0.0, min(1.0, weighted_score)), 4)

    # Confidence calculation based on extraction completeness and valid SymPy equations
    confidence = 1.0
    warnings: List[str] = []
    extraction_incomplete = False

    valid_a = comparison.get("valid_equations_a", 0)
    valid_b = comparison.get("valid_equations_b", 0)

    if extraction_status_a in ("incomplete_ocr_unavailable", "no_equations_found", "failed"):
        extraction_incomplete = True
        confidence -= 0.40
        warnings.append(f"Paper A extraction status is '{extraction_status_a}'.")
    elif extraction_status_a == "partial":
        extraction_incomplete = True
        confidence -= 0.15
        warnings.append("Paper A extraction was partial (some pages/equations required fallback).")

    if extraction_status_b in ("incomplete_ocr_unavailable", "no_equations_found", "failed"):
        extraction_incomplete = True
        confidence -= 0.40
        warnings.append(f"Paper B extraction status is '{extraction_status_b}'.")
    elif extraction_status_b == "partial":
        extraction_incomplete = True
        confidence -= 0.15
        warnings.append("Paper B extraction was partial.")

    if valid_a == 0 or valid_b == 0:
        extraction_incomplete = True
        confidence = min(confidence, 0.30)
        warnings.append(
            f"SymPy parsed {valid_a} equation(s) from Paper A and {valid_b} from Paper B. "
            "Similarity confidence is reduced due to missing symbolic equations."
        )

    confidence = round(max(0.05, min(1.0, confidence)), 2)

    # Build 9-dimension breakdown compatible with the Result UI
    dimension_similarities = [
        {"dimension": "Update equations", "score": round(core.get("equation_similarity", 0.0), 2), "isAmber": core.get("equation_similarity", 0.0) >= 0.8},
        {"dimension": "Operators", "score": round(core.get("operator_similarity", 0.0), 2), "isAmber": core.get("operator_similarity", 0.0) >= 0.8},
        {"dimension": "Variables", "score": round(core.get("variable_role_similarity", 0.0), 2), "isAmber": core.get("variable_role_similarity", 0.0) >= 0.8},
        {"dimension": "Update rule", "score": round(core.get("update_rule_similarity", 0.0), 2), "isAmber": core.get("update_rule_similarity", 0.0) >= 0.8},
        {"dimension": "Search strategy", "score": round(core.get("search_mechanism_similarity", 0.0), 2), "isAmber": core.get("search_mechanism_similarity", 0.0) >= 0.8},
        {"dimension": "Exploration", "score": round(core.get("exploration_similarity", 0.0), 2), "isAmber": False},
        {"dimension": "Exploitation", "score": round(core.get("exploitation_similarity", 0.0), 2), "isAmber": False},
        {"dimension": "Parameter strategy", "score": round(core.get("parameter_strategy_similarity", 0.0), 2), "isAmber": core.get("parameter_strategy_similarity", 0.0) >= 0.8},
        {"dimension": "Algorithm workflow", "score": round(core.get("workflow_similarity", 0.0), 2), "isAmber": False},
    ]

    return {
        "overall_similarity": overall_similarity,
        "confidence_score": confidence,
        "extraction_incomplete": extraction_incomplete,
        "warnings": warnings,
        "weights": weights,
        "dimension_similarities": dimension_similarities,
    }
