from typing import Any, Dict, List
from .normalizer import check_algebraic_equivalence, parse_equation_to_sympy


def _jaccard(set_a: set, set_b: set) -> float:
    if not set_a and not set_b:
        return 1.0
    if not set_a or not set_b:
        return 0.0
    return round(len(set_a.intersection(set_b)) / len(set_a.union(set_b)), 4)


def _text_token_similarity(a: str, b: str) -> float:
    toks_a = set(a.lower().replace(",", " ").replace(";", " ").split())
    toks_b = set(b.lower().replace(",", " ").replace(";", " ").split())
    return _jaccard(toks_a, toks_b)


def compare_algorithms(
    paper_a: Dict[str, Any],
    paper_b: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Compare two algorithms (each containing parsed equations and structural features)
    across mathematical equations, operators, and all 12 structural dimensions.
    """
    eqs_a_raw = paper_a.get("equations", [])
    eqs_b_raw = paper_b.get("equations", [])

    parsed_a = [
        eq if "lhs" in eq else {**eq, **parse_equation_to_sympy(eq.get("raw_text", eq.get("raw", "")))}
        for eq in eqs_a_raw
    ]
    parsed_b = [
        eq if "lhs" in eq else {**eq, **parse_equation_to_sympy(eq.get("raw_text", eq.get("raw", "")))}
        for eq in eqs_b_raw
    ]

    valid_a = [e for e in parsed_a if e.get("is_valid")]
    valid_b = [e for e in parsed_b if e.get("is_valid")]

    matching_equations: List[Dict[str, Any]] = []
    different_equations: List[Dict[str, Any]] = []
    eq_pair_scores: List[float] = []

    for eq_a in valid_a:
        best_score = -1.0
        best_match = None
        best_equiv = False
        best_reason = ""

        for eq_b in valid_b:
            is_equiv, score, reason = check_algebraic_equivalence(eq_a, eq_b)
            if score > best_score:
                best_score = score
                best_match = eq_b
                best_equiv = is_equiv
                best_reason = reason

        if best_match is not None:
            eq_pair_scores.append(best_score)
            entry = {
                "equation_a": eq_a.get("raw") or eq_a.get("raw_text"),
                "equation_b": best_match.get("raw") or best_match.get("raw_text"),
                "canonical_a": eq_a.get("canonical_text"),
                "canonical_b": best_match.get("canonical_text"),
                "algebraically_equivalent": best_equiv,
                "similarity": round(best_score, 4),
                "reason": best_reason,
            }
            if best_equiv or best_score >= 0.85:
                matching_equations.append(entry)
            else:
                different_equations.append(entry)
        else:
            different_equations.append({
                "equation_a": eq_a.get("raw") or eq_a.get("raw_text"),
                "equation_b": None,
                "canonical_a": eq_a.get("canonical_text"),
                "canonical_b": None,
                "algebraically_equivalent": False,
                "similarity": 0.0,
                "reason": "No comparable valid equation in target paper.",
            })

    equation_similarity = (
        round(sum(eq_pair_scores) / max(len(valid_a), len(valid_b), 1), 4)
        if eq_pair_scores
        else 0.0
    )

    # Operators comparison
    feat_a = paper_a.get("features", {})
    feat_b = paper_b.get("features", {})

    ops_a = set(feat_a.get("operator_names", [])) | set(feat_a.get("search_operators", []))
    ops_b = set(feat_b.get("operator_names", [])) | set(feat_b.get("search_operators", []))
    ops_a.discard("Insufficient operator evidence")
    ops_b.discard("Insufficient operator evidence")

    matching_operators = sorted(ops_a.intersection(ops_b))
    different_operators = sorted(ops_a.symmetric_difference(ops_b))
    operator_similarity = _jaccard(ops_a, ops_b)

    # Variables / symbol roles comparison
    syms_a = set(feat_a.get("symbol_names", []))
    syms_b = set(feat_b.get("symbol_names", []))
    # Compare role sets rather than raw symbol names so renamed variables match
    roles_a = {s.get("role") for eq in valid_a for s in eq.get("symbols", [])}
    roles_b = {s.get("role") for eq in valid_b for s in eq.get("symbols", [])}
    variable_role_similarity = _jaccard(roles_a, roles_b) if (roles_a or roles_b) else _jaccard(syms_a, syms_b)

    # 12 structural dimensions comparison
    pos_sim = _text_token_similarity(
        feat_a.get("position_update_mechanism", ""),
        feat_b.get("position_update_mechanism", ""),
    )
    vel_sim = _text_token_similarity(
        feat_a.get("velocity_update_mechanism", ""),
        feat_b.get("velocity_update_mechanism", ""),
    )
    update_rule_similarity = round((pos_sim * 0.65 + vel_sim * 0.35), 4)

    init_sim = _text_token_similarity(
        feat_a.get("population_initialization", ""),
        feat_b.get("population_initialization", ""),
    )
    expl_sim = _jaccard(
        set(feat_a.get("exploration_mechanisms", [])),
        set(feat_b.get("exploration_mechanisms", [])),
    )
    expt_sim = _jaccard(
        set(feat_a.get("exploitation_mechanisms", [])),
        set(feat_b.get("exploitation_mechanisms", [])),
    )
    search_mechanism_similarity = round((expl_sim * 0.5 + expt_sim * 0.5), 4)

    param_sim = _text_token_similarity(
        feat_a.get("parameter_adaptation", ""),
        feat_b.get("parameter_adaptation", ""),
    )
    boundary_sim = _text_token_similarity(
        feat_a.get("boundary_handling", ""),
        feat_b.get("boundary_handling", ""),
    )
    fitness_sim = _text_token_similarity(
        feat_a.get("fitness_evaluation", ""),
        feat_b.get("fitness_evaluation", ""),
    )
    selection_sim = _text_token_similarity(
        feat_a.get("selection_strategy", ""),
        feat_b.get("selection_strategy", ""),
    )
    workflow_base = _text_token_similarity(
        feat_a.get("workflow_type", ""),
        feat_b.get("workflow_type", ""),
    )
    workflow_similarity = round((workflow_base + selection_sim + fitness_sim + boundary_sim + init_sim) / 5.0, 4)

    structural_similarities: List[str] = []
    important_differences: List[str] = []

    dimensions_12 = [
        ("Mathematical equations", equation_similarity, f"{len(matching_equations)} matching, {len(different_equations)} differing"),
        ("Position update mechanism", pos_sim, f"{feat_a.get('position_update_mechanism')} vs {feat_b.get('position_update_mechanism')}"),
        ("Velocity update mechanism", vel_sim, f"{feat_a.get('velocity_update_mechanism')} vs {feat_b.get('velocity_update_mechanism')}"),
        ("Population initialization", init_sim, f"{feat_a.get('population_initialization')} vs {feat_b.get('population_initialization')}"),
        ("Search operators", operator_similarity, f"{len(matching_operators)} shared operator(s)"),
        ("Exploration mechanisms", expl_sim, "Shared exploration dynamics" if expl_sim >= 0.5 else "Distinct exploration mechanisms"),
        ("Exploitation mechanisms", expt_sim, "Shared exploitation dynamics" if expt_sim >= 0.5 else "Distinct exploitation mechanisms"),
        ("Parameter adaptation", param_sim, f"{feat_a.get('parameter_adaptation')} vs {feat_b.get('parameter_adaptation')}"),
        ("Boundary handling", boundary_sim, f"{feat_a.get('boundary_handling')} vs {feat_b.get('boundary_handling')}"),
        ("Fitness evaluation", fitness_sim, f"{feat_a.get('fitness_evaluation')} vs {feat_b.get('fitness_evaluation')}"),
        ("Selection & replacement", selection_sim, f"{feat_a.get('selection_strategy')} vs {feat_b.get('selection_strategy')}"),
        ("Algorithmic workflow", workflow_base, f"{feat_a.get('workflow_type')} vs {feat_b.get('workflow_type')}"),
    ]

    for dim_name, dim_score, detail in dimensions_12:
        if dim_score >= 0.75:
            structural_similarities.append(f"{dim_name}: {detail}")
        elif dim_score < 0.45:
            important_differences.append(f"{dim_name}: {detail}")

    return {
        "valid_equations_a": len(valid_a),
        "valid_equations_b": len(valid_b),
        "matching_equations": matching_equations,
        "different_equations": different_equations,
        "matching_operators": matching_operators,
        "different_operators": different_operators,
        "structural_similarities": structural_similarities,
        "important_differences": important_differences,
        "dimensions_12": [
            {"dimension": name, "score": score, "detail": detail}
            for name, score, detail in dimensions_12
        ],
        "core_scores": {
            "equation_similarity": equation_similarity,
            "update_rule_similarity": update_rule_similarity,
            "search_mechanism_similarity": search_mechanism_similarity,
            "operator_similarity": operator_similarity,
            "parameter_strategy_similarity": param_sim,
            "workflow_similarity": workflow_similarity,
            "variable_role_similarity": variable_role_similarity,
            "exploration_similarity": expl_sim,
            "exploitation_similarity": expt_sim,
        },
    }
