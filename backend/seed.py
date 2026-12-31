from typing import List, Dict, Any
from sqlalchemy.orm import Session

from .models import AlgorithmFeature, ExtractedEquation, ResearchPaper
from .engine.extractor import detect_operators_in_text
from .engine.normalizer import parse_equation_to_sympy
from .engine.structural import extract_structural_features

REFERENCE_ALGORITHMS: List[Dict[str, Any]] = [
    {
        "code": "PSO",
        "name": "Particle Swarm Optimization",
        "author": "Kennedy & Eberhart",
        "year": 1995,
        "category": "Swarm-based",
        "description": "Population-based swarm optimizer updating particle velocity using inertia, personal best, and global best.",
        "equations": [
            "v_i(t+1) = w * v_i(t) + c_1 * r_1 * (p_i - x_i(t)) + c_2 * r_2 * (g - x_i(t))",
            "x_i(t+1) = x_i(t) + v_i(t+1)",
        ],
        "text": "Particle Swarm Optimization uses a homogeneous population of particles. Velocity update combines inertia weight w, cognitive personal best p_i, and social global best g with uniform random r_1, r_2. Position update is additive via velocity. Fitness function evaluates candidate solutions synchronously.",
    },
    {
        "code": "GWO",
        "name": "Grey Wolf Optimizer",
        "author": "Mirjalili et al.",
        "year": 2014,
        "category": "Bio-inspired",
        "description": "Swarm optimizer inspired by grey wolf leadership hierarchy (alpha, beta, delta) and encircling prey.",
        "equations": [
            "D_alpha = |C_1 * X_alpha - X(t)|",
            "X_1 = X_alpha - A_1 * D_alpha",
            "X(t+1) = (X_1 + X_2 + X_3) / 3",
        ],
        "text": "Grey Wolf Optimizer ranks candidate solutions into alpha, beta, delta, and omega hierarchy. Parameter a decreases linearly from 2 to 0. Exploration occurs when |A| > 1 and exploitation via encircling and direct multi-leader averaging.",
    },
    {
        "code": "WOA",
        "name": "Whale Optimization Algorithm",
        "author": "Mirjalili & Lewis",
        "year": 2016,
        "category": "Bio-inspired",
        "description": "Bio-inspired optimizer modeling humpback whale bubble-net hunting via shrinking encircling and spiral updating.",
        "equations": [
            "D = |C * X_star - X(t)|",
            "X(t+1) = X_star - A * D",
            "X(t+1) = D_prime * exp(b * l) * cos(2 * pi * l) + X_star",
        ],
        "text": "Whale Optimization Algorithm uses a single best leader X_star and probability-branched update between shrinking encircling and logarithmic spiral bubble-net attack. Exploration selects a random agent when |A| >= 1.",
    },
    {
        "code": "DE",
        "name": "Differential Evolution",
        "author": "Storn & Price",
        "year": 1997,
        "category": "Evolutionary",
        "description": "Evolutionary optimizer using vector difference mutation, binomial crossover, and greedy selection.",
        "equations": [
            "v_i(t+1) = x_r1(t) + F * (x_r2(t) - x_r3(t))",
        ],
        "text": "Differential Evolution generates mutant vectors via scaled vector differences F * (x_r2 - x_r3), applies binomial crossover with rate CR, and performs greedy pairwise replacement based on objective fitness.",
    },
    {
        "code": "ABC",
        "name": "Artificial Bee Colony",
        "author": "Karaboga",
        "year": 2005,
        "category": "Swarm-based",
        "description": "Swarm optimizer with employed, onlooker, and scout bee phases using neighborhood difference perturbation.",
        "equations": [
            "v_i(t+1) = x_i(t) + phi * (x_i(t) - x_k(t))",
        ],
        "text": "Artificial Bee Colony divides the swarm into employed, onlooker, and scout bees (multi-phase role-based loop). Onlookers use fitness-proportional selection and scouts perform random reset upon abandonment.",
    },
    {
        "code": "FA",
        "name": "Firefly Algorithm",
        "author": "Yang",
        "year": 2009,
        "category": "Bio-inspired",
        "description": "Bio-inspired optimizer where fireflies move toward brighter peers with exponential distance attenuation.",
        "equations": [
            "x_i(t+1) = x_i(t) + beta_0 * exp(-gamma * r_ij^2) * (x_j(t) - x_i(t)) + alpha * (rand - 0.5)",
        ],
        "text": "Firefly Algorithm attracts each agent toward brighter solutions using exponential light absorption decay exp(-gamma * r^2) plus random walk perturbation alpha.",
    },
    {
        "code": "SCA",
        "name": "Sine Cosine Algorithm",
        "author": "Mirjalili",
        "year": 2016,
        "category": "Math-inspired",
        "description": "Math-inspired optimizer oscillating solutions toward or outward from the destination using sine and cosine.",
        "equations": [
            "X(t+1) = X(t) + r_1 * sin(r_2) * |r_3 * P - X(t)|",
            "X(t+1) = X(t) + r_1 * cos(r_2) * |r_3 * P - X(t)|",
        ],
        "text": "Sine Cosine Algorithm switches between sine and cosine trigonometric updates. Parameter r_1 decreases linearly to balance outer exploration (r_1 > 1) and inner exploitation.",
    },
    {
        "code": "BA",
        "name": "Bat Algorithm",
        "author": "Yang",
        "year": 2010,
        "category": "Bio-inspired",
        "description": "Bio-inspired echolocation optimizer with frequency-modulated velocity and local random walk.",
        "equations": [
            "f_i = f_min + (f_max - f_min) * beta",
            "v_i(t+1) = v_i(t) + (x_i(t) - x_star) * f_i",
            "x_i(t+1) = x_i(t) + v_i(t+1)",
        ],
        "text": "Bat Algorithm updates pulse frequency, velocity toward global best x_star, and position, with adaptive loudness and pulse emission rate.",
    },
    {
        "code": "CS",
        "name": "Cuckoo Search",
        "author": "Yang & Deb",
        "year": 2009,
        "category": "Bio-inspired",
        "description": "Bio-inspired optimizer combining Levy flight global search with fraction-based nest abandonment.",
        "equations": [
            "x_i(t+1) = x_i(t) + alpha * levy(lam)",
        ],
        "text": "Cuckoo Search uses heavy-tailed Levy flight steps for global exploration and greedy fitness replacement with nest abandonment probability p_a.",
    },
    {
        "code": "HHO",
        "name": "Harris Hawks Optimization",
        "author": "Heidari et al.",
        "year": 2019,
        "category": "Bio-inspired",
        "description": "Population-based optimizer modeling Harris hawks cooperative surprise pounce and escaping energy.",
        "equations": [
            "X(t+1) = X_rabbit - E * |J * X_rabbit - X(t)|",
        ],
        "text": "Harris Hawks Optimization transitions from exploration to soft/hard besiege exploitation based on linearly decreasing escaping energy E and Levy flight dives.",
    },
    {
        "code": "TLBO",
        "name": "Teaching-Learning-Based Optimization",
        "author": "Rao et al.",
        "year": 2011,
        "category": "Human-inspired",
        "description": "Parameter-less optimizer with teacher phase (mean-to-best) and learner phase (peer interaction).",
        "equations": [
            "X_new = X_old + r * (X_teacher - T_F * X_mean)",
        ],
        "text": "Teaching-Learning-Based Optimization is a parameter-less algorithm with two phases: teacher phase moving toward best solution and learner phase comparing random peers with greedy selection.",
    },
    {
        "code": "GSA",
        "name": "Gravitational Search Algorithm",
        "author": "Rashedi et al.",
        "year": 2009,
        "category": "Physics-inspired",
        "description": "Physics-inspired optimizer modeling Newtonian gravity and mass interactions among agents.",
        "equations": [
            "v_i(t+1) = rand * v_i(t) + a_i(t)",
            "x_i(t+1) = x_i(t) + v_i(t+1)",
        ],
        "text": "Gravitational Search Algorithm computes agent masses from fitness, gravitational constant G decaying exponentially over time, acceleration a_i, and velocity-position updates.",
    },
]

# Additional catalog entries (total 34 indexed baselines)
EXTRA_REFERENCES = [
    ("ACO", "Ant Colony Optimization", 1992, "Dorigo", "Swarm-based"),
    ("GA", "Genetic Algorithm", 1975, "Holland", "Evolutionary"),
    ("ES", "Evolution Strategies", 1973, "Rechenberg", "Evolutionary"),
    ("SMA", "Slime Mould Algorithm", 2020, "Li et al.", "Bio-inspired"),
    ("AOA", "Arithmetic Optimization Algorithm", 2021, "Abualigah et al.", "Math-inspired"),
    ("SSA", "Salp Swarm Algorithm", 2017, "Mirjalili et al.", "Bio-inspired"),
    ("MFO", "Moth-Flame Optimization", 2015, "Mirjalili", "Bio-inspired"),
    ("DA", "Dragonfly Algorithm", 2016, "Mirjalili", "Bio-inspired"),
    ("ICA", "Imperialist Competitive Algorithm", 2007, "Atashpaz-Gargari", "Socio-political"),
    ("BBO", "Biogeography-Based Optimization", 2008, "Simon", "Ecology"),
    ("SA", "Simulated Annealing", 1983, "Kirkpatrick et al.", "Physics-inspired"),
    ("TS", "Tabu Search", 1986, "Glover", "Trajectory-based"),
    ("HS", "Harmony Search", 2001, "Geem et al.", "Music-inspired"),
    ("WDO", "Wind Driven Optimization", 2010, "Bayraktar et al.", "Physics-inspired"),
    ("CRO", "Chemical Reaction Optimization", 2010, "Lam & Li", "Chemical"),
    ("FOA", "Fruit Fly Optimization Algorithm", 2012, "Pan", "Bio-inspired"),
    ("KH", "Krill Herd Algorithm", 2012, "Gandomi & Alavi", "Bio-inspired"),
    ("CFO", "Central Force Optimization", 2007, "Formato", "Physics-inspired"),
    ("BFOA", "Bacterial Foraging Optimization", 2002, "Passino", "Bio-inspired"),
    ("Jaya", "Jaya Algorithm", 2016, "Rao", "Parameter-less"),
    ("Rao-1", "Rao Algorithms", 2020, "Rao", "Parameter-less"),
    ("RUN", "Runge Kutta Optimizer", 2021, "Ahmadianfar et al.", "Math-inspired"),
]


def seed_reference_algorithms(db: Session) -> int:
    """Seed published reference metaheuristics into MySQL if not already present."""
    existing_codes = {
        r[0].upper()
        for r in db.query(ResearchPaper.short_code).filter(ResearchPaper.is_reference.is_(True)).all()
    }
    inserted = 0

    for ref in REFERENCE_ALGORITHMS:
        if ref["code"].upper() in existing_codes:
            continue
        paper = ResearchPaper(
            user_id=None,
            title=ref["name"],
            short_code=ref["code"],
            category=ref["category"],
            description=ref["description"],
            filename=f"{ref['code'].lower()}_reference.txt",
            file_size=len(ref["text"]),
            extracted_text=ref["text"],
            extraction_status="complete",
            extraction_warnings=[],
            is_reference=True,
            citation=f"{ref['author']}, {ref['year']}",
            author=ref["author"],
            year=ref["year"],
        )
        db.add(paper)
        db.flush()

        parsed_list = []
        for idx, raw_eq in enumerate(ref["equations"], start=1):
            parsed = parse_equation_to_sympy(raw_eq)
            ops = detect_operators_in_text(raw_eq)
            parsed["operators"] = ops
            parsed_list.append(parsed)
            db.add(
                ExtractedEquation(
                    paper_id=paper.id,
                    equation_index=idx,
                    equation_number=f"({idx})",
                    raw_text=raw_eq,
                    latex_text=raw_eq,
                    canonical_text=parsed.get("canonical_text"),
                    sympy_repr=parsed.get("sympy_repr"),
                    context_text=ref["description"],
                    operators=ops,
                    symbols=parsed.get("symbols", []),
                    is_valid_sympy=bool(parsed.get("is_valid")),
                )
            )

        feats = extract_structural_features(ref["text"], parsed_list)
        db.add(
            AlgorithmFeature(
                paper_id=paper.id,
                position_update_mechanism=feats["position_update_mechanism"],
                velocity_update_mechanism=feats["velocity_update_mechanism"],
                population_initialization=feats["population_initialization"],
                search_operators=feats["search_operators"],
                exploration_mechanisms=feats["exploration_mechanisms"],
                exploitation_mechanisms=feats["exploitation_mechanisms"],
                parameter_adaptation=feats["parameter_adaptation"],
                boundary_handling=feats["boundary_handling"],
                fitness_evaluation=feats["fitness_evaluation"],
                selection_strategy=feats["selection_strategy"],
                workflow_type=feats["workflow_type"],
                feature_vector=feats["feature_vector"],
            )
        )
        inserted += 1

    for code, name, year, author, cat in EXTRA_REFERENCES:
        if code.upper() in existing_codes:
            continue
        paper = ResearchPaper(
            user_id=None,
            title=name,
            short_code=code,
            category=cat,
            description=f"{name} ({author}, {year}) indexed in reference catalog.",
            filename=None,
            file_size=0,
            extracted_text=f"{name} by {author} ({year}). Category: {cat}.",
            extraction_status="metadata_only",
            extraction_warnings=["Reference catalog metadata entry; full equations not yet indexed."],
            is_reference=True,
            citation=f"{author}, {year}",
            author=author,
            year=year,
        )
        db.add(paper)
        inserted += 1

    db.commit()
    return inserted
