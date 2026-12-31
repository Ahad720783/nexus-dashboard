import re
from typing import Any, Dict, List


def extract_structural_features(
    text: str,
    parsed_equations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Extract the 12 algorithmic structural dimensions from parsed SymPy equations
    and supporting document/pseudocode text.
    """
    all_ops = set()
    all_syms = set()
    eq_texts = []
    has_trigonometric = False
    has_exponential = False
    has_abs = False
    has_velocity = False
    has_leader_hierarchy = False
    has_pbest_gbest = False
    has_diff_mutation = False
    has_time_decay = False

    for eq in parsed_equations:
        raw = eq.get("raw", "")
        cleaned = eq.get("cleaned", "")
        eq_texts.append(cleaned)
        for op in eq.get("operators", []):
            all_ops.add(op)
        for s in eq.get("symbols", []):
            sym_name = s["symbol"]
            all_syms.add(sym_name)
            if re.match(r"^(?:v|V|u|U)(?:_next)?$", sym_name):
                has_velocity = True
            if re.match(r"^(?:X_alpha|X_beta|X_delta)$", sym_name, re.IGNORECASE):
                has_leader_hierarchy = True
            if re.match(r"^(?:pbest|P_best|p_i|gbest|G_best|g)$", sym_name, re.IGNORECASE):
                has_pbest_gbest = True

        low = cleaned.lower()
        if "sin(" in low or "cos(" in low:
            has_trigonometric = True
        if "exp(" in low or "**" in low or "^" in raw:
            has_exponential = True
        if "abs(" in low or "|" in raw:
            has_abs = True
        if re.search(r"\bt\s*/\s*t|\bw_max\b|\bw_min\b|\blinear\s*decay", low):
            has_time_decay = True
        if re.search(r"x_r1|x_r2|x_r3|f\s*\*\s*\(.*?-.*?\)", low):
            has_diff_mutation = True

    body = (text or "").lower()

    # 1. Position update mechanism
    if has_velocity and any(re.search(r"x_next\s*=\s*x\s*\+\s*v", e.lower()) for e in eq_texts):
        pos_mech = "Additive velocity-mediated position update"
    elif has_leader_hierarchy or re.search(r"\(\s*x_1\s*\+\s*x_2\s*\+\s*x_3\s*\)\s*/\s*3", body):
        pos_mech = "Direct multi-leader position averaging"
    elif has_trigonometric and has_exponential:
        pos_mech = "Branch-selected spiral and encircling update"
    elif has_trigonometric:
        pos_mech = "Trigonometric (sine/cosine) oscillatory update"
    elif has_diff_mutation:
        pos_mech = "Differential vector mutation + crossover"
    elif has_exponential:
        pos_mech = "Exponential distance-attenuated attraction"
    elif parsed_equations:
        pos_mech = "Direct iterative state perturbation"
    else:
        pos_mech = "Unspecified (no position update equation extracted)"

    # 2. Velocity update mechanism
    if has_velocity:
        vel_mech = "Inertia + cognitive/social difference-vector velocity"
    else:
        vel_mech = "None (position-only update without velocity memory)"

    # 3. Population initialization
    if re.search(r"opposition[- ]based|obl\b", body):
        init_mech = "Opposition-based initialization"
    elif re.search(r"chaotic\s+(?:map|initialization|sequence)|logistic\s+map|tent\s+map", body):
        init_mech = "Chaotic sequence initialization"
    elif re.search(r"uniform(?:ly)?\s+(?:random|distributed)|random(?:ly)?\s+initializ", body):
        init_mech = "Uniform random initialization within bounds"
    elif re.search(r"\binitializ", body):
        init_mech = "Stochastic population initialization"
    else:
        init_mech = "Unspecified in extracted text"

    # 4. Search operators
    search_ops: List[str] = []
    if any("-" in e or "⊖" in e for e in eq_texts):
        search_ops.append("Difference vectors")
    if any("+" in e or "⊕" in e for e in eq_texts):
        search_ops.append("Weighted additive combination")
    if has_trigonometric:
        search_ops.append("Trigonometric scaling (sin/cos)")
    if has_exponential:
        search_ops.append("Exponential / power scaling")
    if has_abs:
        search_ops.append("Absolute distance norm")
    if re.search(r"levy|lévy", body):
        search_ops.append("Levy flight step")
    if re.search(r"\bcrossover\b", body):
        search_ops.append("Crossover operator")
    if re.search(r"\bmutation\b", body):
        search_ops.append("Mutation operator")
    if not search_ops:
        search_ops.append("Insufficient operator evidence")

    # 5. Exploration mechanisms
    exploration_mechs: List[str] = []
    if has_velocity:
        exploration_mechs.append("Velocity momentum and stochastic cognitive/social scaling")
    if re.search(r"\|\s*a\s*\|\s*>\s*1|random\s+(?:agent|whale|search)|x_rand", body):
        exploration_mechs.append("Random-agent divergence (|A| > 1 / random target)")
    if re.search(r"levy|lévy", body):
        exploration_mechs.append("Heavy-tailed Levy flight jumps")
    if has_diff_mutation:
        exploration_mechs.append("Differential vector perturbation across random peers")
    if has_trigonometric:
        exploration_mechs.append("Oscillatory trigonometric outer-space sampling")
    if not exploration_mechs:
        exploration_mechs.append("Stochastic coefficient perturbation")

    # 6. Exploitation mechanisms
    exploitation_mechs: List[str] = []
    if has_pbest_gbest:
        exploitation_mechs.append("Attraction toward personal and global best memory")
    if has_leader_hierarchy:
        exploitation_mechs.append("Convergence toward top-ranked hierarchy leaders (alpha, beta, delta)")
    if has_time_decay or re.search(r"decreases?\s+linearly|shrinking\s+encircling|inertia\s+decay", body):
        exploitation_mechs.append("Time-varying parameter decay narrowing step size")
    if re.search(r"greedy\s+selection|better\s+fitness", body):
        exploitation_mechs.append("Greedy fitness-based replacement")
    if not exploitation_mechs:
        exploitation_mechs.append("Local neighborhood attraction around best solution")

    # 7. Parameter adaptation strategy
    if re.search(r"self[- ]adaptive|fuzzy|rl\b|reinforcement|adaptively\s+updated", body):
        param_strategy = "Adaptive / feedback-driven parameter control"
    elif has_time_decay or re.search(r"w_max|w_min|linearly\s+decreas|2\s*-\s*2\s*\*\s*t", body):
        param_strategy = "Deterministic time-varying (linear decay) schedule"
    elif re.search(r"chaotic", body):
        param_strategy = "Chaotic parameter modulation"
    elif re.search(r"parameter[- ]less", body):
        param_strategy = "Parameter-less formulation"
    else:
        param_strategy = "Fixed / constant control parameters"

    # 8. Boundary handling
    if re.search(r"clamp|clip|bound|ub|lb|upper\s+bound|lower\s+bound", body):
        boundary = "Bound clamping / feasibility check"
    elif re.search(r"reflect|absorb|re[- ]?initializ", body):
        boundary = "Boundary reflection or re-initialization"
    else:
        boundary = "Unspecified in extracted equations"

    # 9. Fitness evaluation
    if re.search(r"multi[- ]objective|pareto", body):
        fitness_eval = "Multi-objective Pareto fitness evaluation"
    elif re.search(r"fitness|objective\s+function|cost\s+function|f\(x\)", body):
        fitness_eval = "Single-objective scalar fitness evaluation"
    else:
        fitness_eval = "Iterative objective evaluation (inferred)"

    # 10. Selection and replacement strategy
    if re.search(r"greedy\s+(?:selection|replacement)|if\s+f\(", body):
        selection = "Greedy pairwise replacement"
    elif has_leader_hierarchy:
        selection = "Elite hierarchy ranking (top-k leaders)"
    elif re.search(r"tournament|roulette|proportional\s+selection", body):
        selection = "Fitness-proportional / tournament selection"
    else:
        selection = "Direct synchronous state replacement with best-memory update"

    # 11. Overall algorithmic workflow
    if re.search(r"employed.*onlooker.*scout|multi[- ]phase", body):
        workflow = "Multi-phase role-based iterative loop"
    elif has_trigonometric and has_exponential:
        workflow = "Probability-branched iterative loop"
    else:
        workflow = "Synchronous population-based iterative loop"

    # Feature vector for UI table
    feature_vector = [
        {"feature": "Position update", "value": pos_mech, "evidence": eq_texts[0] if eq_texts else "No equation extracted"},
        {"feature": "Velocity update", "value": vel_mech, "evidence": "Velocity symbol V/v present" if has_velocity else "No velocity symbol"},
        {"feature": "Search operators", "value": ", ".join(search_ops[:4]), "evidence": f"{len(search_ops)} operator(s) detected"},
        {"feature": "Parameter strategy", "value": param_strategy, "evidence": "Time-dependent schedule" if has_time_decay else "Static/constant terms"},
        {"feature": "Boundary handling", "value": boundary, "evidence": "Text/pseudocode inspection"},
        {"feature": "Selection & workflow", "value": f"{selection}; {workflow}", "evidence": "Iterative structure"},
    ]

    return {
        "position_update_mechanism": pos_mech,
        "velocity_update_mechanism": vel_mech,
        "population_initialization": init_mech,
        "search_operators": search_ops,
        "exploration_mechanisms": exploration_mechs,
        "exploitation_mechanisms": exploitation_mechs,
        "parameter_adaptation": param_strategy,
        "boundary_handling": boundary,
        "fitness_evaluation": fitness_eval,
        "selection_strategy": selection,
        "workflow_type": workflow,
        "feature_vector": feature_vector,
        "summary_blocks": {
            "searchStrategy": [
                workflow,
                selection,
                f"Initialization: {init_mech}",
                f"Fitness: {fitness_eval}",
            ],
            "explorationMechanism": exploration_mechs,
            "exploitationMechanism": exploitation_mechs,
        },
        "symbol_names": sorted(all_syms),
        "operator_names": sorted(all_ops),
    }
