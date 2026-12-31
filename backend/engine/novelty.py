from typing import Any, Dict, List


def evaluate_novelty(
    comparison: Dict[str, Any],
    similarity_result: Dict[str, Any],
    paper_a_name: str = "Paper A",
    paper_b_name: str = "Paper B",
) -> Dict[str, Any]:
    """
    Evidence-based novelty evaluation distinguishing:
    - Mathematical equivalence
    - Structural similarity
    - Research novelty

    Classifications:
    - Potentially Equivalent
    - Highly Similar
    - Structurally Similar
    - Partially Novel
    - Potentially Novel
    - Insufficient Evidence
    """
    overall = similarity_result.get("overall_similarity", 0.0)
    confidence = similarity_result.get("confidence_score", 0.0)
    extraction_incomplete = similarity_result.get("extraction_incomplete", False)
    core = comparison.get("core_scores", {})
    eq_sim = core.get("equation_similarity", 0.0)
    op_sim = core.get("operator_similarity", 0.0)
    param_sim = core.get("parameter_strategy_similarity", 0.0)
    update_sim = core.get("update_rule_similarity", 0.0)
    valid_a = comparison.get("valid_equations_a", 0)
    valid_b = comparison.get("valid_equations_b", 0)

    if valid_a == 0 or valid_b == 0 or confidence < 0.35:
        classification = "Insufficient Evidence"
        summary_title = f"Insufficient symbolic evidence to classify {paper_a_name} vs {paper_b_name}"
        explanation = (
            "One or both documents yielded too few valid SymPy-parsed equations to support "
            "a reliable mathematical equivalence or novelty verdict. Review extraction warnings "
            "or supply explicit LaTeX/mathematical update equations."
        )
    elif overall >= 0.90 and eq_sim >= 0.85:
        classification = "Potentially Equivalent"
        summary_title = f"{paper_a_name} is mathematically equivalent to {paper_b_name}"
        explanation = (
            f"Canonical SymPy analysis shows an overall weighted similarity of {overall:.2f} "
            f"(equation similarity {eq_sim:.2f}). Update equations reduce to the same algebraic "
            "form after variable and parameter normalization."
        )
    elif overall >= 0.75:
        classification = "Highly Similar"
        summary_title = f"{paper_a_name} is highly similar to {paper_b_name}"
        explanation = (
            f"Overall similarity is {overall:.2f}. The core update rule ({update_sim:.2f}) and "
            f"operator set ({op_sim:.2f}) are largely preserved, with differences mainly in "
            "parameter adaptation schedules or minor auxiliary terms."
        )
    elif overall >= 0.55:
        classification = "Structurally Similar"
        summary_title = f"{paper_a_name} shares structural mechanisms with {paper_b_name}"
        explanation = (
            f"Overall similarity is {overall:.2f}. While the exact update equations differ "
            f"(equation similarity {eq_sim:.2f}), both algorithms share comparable search dynamics, "
            "exploration/exploitation patterns, or workflow structures."
        )
    elif overall >= 0.35:
        classification = "Partially Novel"
        summary_title = f"{paper_a_name} introduces distinct modifications relative to {paper_b_name}"
        explanation = (
            f"Overall similarity is {overall:.2f}. Meaningful differences exist in operators, "
            "update equations, or search strategies, though some foundational metaheuristic "
            "patterns overlap."
        )
    else:
        classification = "Potentially Novel"
        summary_title = f"{paper_a_name} is structurally distinct from {paper_b_name}"
        explanation = (
            f"Overall similarity is {overall:.2f} with low overlap in canonical equations "
            f"({eq_sim:.2f}) and operators ({op_sim:.2f}). Note: structural distinction against "
            f"{paper_b_name} does not guarantee global research novelty across all published literature."
        )

    if extraction_incomplete and classification != "Insufficient Evidence":
        explanation += (
            f" (Confidence reduced to {confidence:.2f} due to partial/incomplete document extraction.)"
        )

    novelty_criteria: List[Dict[str, Any]] = [
        {
            "criterion": "New mathematical update equation",
            "outcome": "Yes" if eq_sim < 0.80 else "No",
            "isYes": eq_sim < 0.80,
            "basis": f"SymPy canonical equation similarity = {eq_sim:.2f}",
        },
        {
            "criterion": "New operator family introduced",
            "outcome": "Yes" if op_sim < 0.70 else "No",
            "isYes": op_sim < 0.70,
            "basis": f"Operator Jaccard similarity = {op_sim:.2f}",
        },
        {
            "criterion": "Distinct update rule mechanism",
            "outcome": "Yes" if update_sim < 0.75 else "No",
            "isYes": update_sim < 0.75,
            "basis": f"Position/velocity mechanism similarity = {update_sim:.2f}",
        },
        {
            "criterion": "Modified parameter adaptation",
            "outcome": "Yes" if param_sim < 0.80 else "No",
            "isYes": param_sim < 0.80,
            "basis": f"Parameter strategy similarity = {param_sim:.2f}",
        },
        {
            "criterion": "Extraction completeness sufficient",
            "outcome": "Yes" if not extraction_incomplete else "Partial / Low",
            "isYes": not extraction_incomplete,
            "basis": f"Confidence score = {confidence:.2f}",
        },
        {
            "criterion": "Close structural match detected",
            "outcome": f"Yes — {paper_b_name}" if overall >= 0.75 else "No",
            "isYes": overall >= 0.75,
            "basis": f"Weighted similarity = {overall:.2f}",
        },
    ]

    return {
        "classification": classification,
        "summary_title": summary_title,
        "explanation": explanation,
        "novelty_criteria": novelty_criteria,
    }
