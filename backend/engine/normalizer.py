import itertools
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

# Unicode and LaTeX symbol replacements to clean ASCII-SymPy form
UNICODE_MAP = {
    "←": "=",
    "\\leftarrow": "=",
    "⊕": "+",
    "\\oplus": "+",
    "⊖": "-",
    "\\ominus": "-",
    "·": "*",
    "\\cdot": "*",
    "×": "*",
    "\\times": "*",
    "−": "-",
    "–": "-",
    "α": "alpha",
    "\\alpha": "alpha",
    "β": "beta",
    "\\beta": "beta",
    "γ": "gamma",
    "\\gamma": "gamma",
    "δ": "delta",
    "\\delta": "delta",
    "ω": "w",
    "\\omega": "w",
    "π": "pi",
    "\\pi": "pi",
    "ϕ": "phi",
    "φ": "phi",
    "\\phi": "phi",
    "\\varphi": "phi",
    "λ": "lam",
    "\\lambda": "lam",
    "σ": "sigma",
    "\\sigma": "sigma",
    "μ": "mu",
    "\\mu": "mu",
    "₁": "_1",
    "₂": "_2",
    "₃": "_3",
    "₀": "_0",
}

ROLE_PATTERNS = [
    ("State variable", re.compile(r"^(?:x|y|X|Y|v|V|u|U|S\d+)(?:_next|_t|_t1)?$")),
    ("Memory", re.compile(r"^(?:pbest|gbest|P_best|G_best|P|G|X_alpha|X_beta|X_delta|X_star|X_p|p_i|g)$", re.IGNORECASE)),
    ("Stochastic", re.compile(r"^(?:r_?\d+|rand|phi|l|levy)$", re.IGNORECASE)),
    ("Time / Iteration", re.compile(r"^(?:t|T|MaxIter|iter)$")),
    ("Control parameter", re.compile(r"^(?:w|omega|c_?\d+|alpha_?\d*|beta_?\d*|gamma|F|CR|a|A|C|b|k)$", re.IGNORECASE)),
]


def classify_symbol_role(sym_name: str) -> Tuple[str, str]:
    """Classify a symbol into (role, human_interpretation)."""
    s = sym_name.strip()
    if re.match(r"^(?:x|y|X|Y)(?:_next)?$", s):
        return "State variable", "Candidate position" + (" at t+1" if "_next" in s else " at t")
    if re.match(r"^(?:v|V|u|U)(?:_next)?$", s):
        return "State variable", "Velocity / step vector" + (" at t+1" if "_next" in s else " at t")
    if re.match(r"^(?:pbest|P_best|p_i|P)$", s, re.IGNORECASE):
        return "Memory", "Personal best position"
    if re.match(r"^(?:gbest|G_best|g|G|X_star)$", s, re.IGNORECASE):
        return "Memory", "Global best / leader position"
    if re.match(r"^X_(?:alpha|beta|delta)$", s, re.IGNORECASE):
        return "Memory", "Hierarchy leader position"
    if re.match(r"^(?:r_?\d+|rand|phi|l)$", s, re.IGNORECASE):
        return "Stochastic", "Random / stochastic variate"
    if s in ("t", "T", "MaxIter"):
        return "Time / Iteration", "Iteration index / maximum iterations"
    for role, pat in ROLE_PATTERNS:
        if pat.match(s):
            return role, f"Algorithm parameter ({s})"
    return "Parameter / Variable", f"Symbolic term ({s})"


def _preprocess_latex_and_unicode(expr_str: str) -> str:
    """Convert LaTeX constructs, Unicode symbols, and time-indexed variables into SymPy-friendly text."""
    s = expr_str.strip()
    # Strip surrounding $ or \[ \]
    s = re.sub(r"^\$+|\$+$", "", s).strip()
    s = s.replace("\\[", "").replace("\\]", "").strip()

    # Replace Unicode & LaTeX operators/Greek letters
    for k, v in UNICODE_MAP.items():
        s = s.replace(k, v)

    # \frac{a}{b} -> ((a)/(b))
    for _ in range(5):
        new_s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", s)
        if new_s == s:
            break
        s = new_s

    # \sin, \cos, \exp, \sqrt, \log, \ln, \text{...}
    s = re.sub(r"\\(?:sin|cos|tan|exp|log|sqrt)\b", lambda m: m.group(0)[1:], s)
    s = s.replace("\\ln", "log")
    s = re.sub(r"\\text\{([^}]+)\}", r"\1", s)
    s = s.replace("\\left|", "|").replace("\\right|", "|")
    s = s.replace("\\left(", "(").replace("\\right)", ")")
    s = s.replace("\\left[", "[").replace("\\right]", "]")

    # Convert e^{...} -> exp(...)
    s = re.sub(r"\be\^\{([^{}]+)\}", r"exp(\1)", s)
    s = re.sub(r"\be\^\(([^()]+)\)", r"exp(\1)", s)

    # Convert |...| into Abs(...)
    # Handle single-level absolute value bars
    while re.search(r"\|([^|]+)\|", s):
        s = re.sub(r"\|([^|]+)\|", r"Abs(\1)", s)

    # Normalize indexed time variables:
    # e.g., x_i(t+1), x_{i}(t+1), X(t+1), X_{t+1}, x[t+1] -> x_next
    s = re.sub(
        r"\b([A-Za-z]+)(?:_\{?[a-zA-Z0-9,]+\}?)?\s*[\(\[]\s*[tT]\s*\+\s*1\s*[\)\]]",
        r"\1_next",
        s,
    )
    s = re.sub(
        r"\b([A-Za-z]+)_\{[tT]\s*\+\s*1\}",
        r"\1_next",
        s,
    )
    # e.g., x_i(t), x(t), X_t, w(t), X_{i,t} -> x (or w_t if w(t))
    s = re.sub(
        r"\b([A-Za-z]+)(?:_\{?[a-zA-Z0-9,]+\}?)?\s*[\(\[]\s*[tT]\s*[\)\]]",
        r"\1",
        s,
    )
    s = re.sub(r"\b([A-Za-z]+)_\{?t\}?\b", r"\1", s)

    # Normalize common subscripted symbols: c_{1} -> c_1, X_{\alpha} -> X_alpha, X^* -> X_star
    s = s.replace("X^*", "X_star").replace("X*", "X_star")
    s = s.replace("D'", "D_prime")
    s = re.sub(r"([A-Za-z]+)_\{([A-Za-z0-9]+)\}", r"\1_\2", s)
    # Remove any remaining curly braces
    s = s.replace("{", "(").replace("}", ")")
    # Remove trailing equation numbers like (1)
    s = re.sub(r"\s+\(\d+(?:\.\d+)?\)\s*$", "", s)
    return s.strip()


def _build_local_dict(expr_str: str) -> Dict[str, Any]:
    """Build explicit SymPy Symbol / Function mapping so single-char or multi-char names parse cleanly."""
    tokens = set(re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", expr_str))
    reserved = {"sin", "cos", "tan", "exp", "log", "sqrt", "Abs", "min", "max", "pi", "E"}
    local_dict: Dict[str, Any] = {
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "exp": sp.exp,
        "log": sp.log,
        "sqrt": sp.sqrt,
        "Abs": sp.Abs,
        "pi": sp.pi,
        "E": sp.E,
    }
    for tok in tokens:
        if tok not in reserved and tok not in local_dict:
            local_dict[tok] = sp.Symbol(tok, real=True)
    return local_dict


def parse_equation_to_sympy(raw_eq: str) -> Dict[str, Any]:
    """
    Parse an equation string into SymPy LHS & RHS, extract symbols,
    and produce canonical normalized representations.
    """
    cleaned = _preprocess_latex_and_unicode(raw_eq)
    if "=" not in cleaned:
        return {
            "raw": raw_eq,
            "cleaned": cleaned,
            "is_valid": False,
            "error": "No equality/assignment operator found",
            "lhs": None,
            "rhs": None,
            "canonical_text": cleaned,
            "sympy_repr": None,
            "symbols": [],
        }

    lhs_str, rhs_str = cleaned.split("=", 1)
    lhs_str, rhs_str = lhs_str.strip(), rhs_str.strip()

    try:
        local_dict = _build_local_dict(cleaned)
        lhs_expr = parse_expr(lhs_str, local_dict=local_dict, transformations=TRANSFORMS)
        rhs_expr = parse_expr(rhs_str, local_dict=local_dict, transformations=TRANSFORMS)
        rhs_simplified = sp.simplify(rhs_expr)

        all_syms = sorted(
            {str(s) for s in lhs_expr.free_symbols.union(rhs_simplified.free_symbols)}
        )
        symbol_details = []
        for sym_name in all_syms:
            role, interp = classify_symbol_role(sym_name)
            symbol_details.append({
                "symbol": sym_name,
                "role": role,
                "interpretation": interp,
            })

        canonical_text = f"{sp.sstr(lhs_expr)} = {sp.sstr(rhs_simplified)}"
        return {
            "raw": raw_eq,
            "cleaned": cleaned,
            "is_valid": True,
            "error": None,
            "lhs": lhs_expr,
            "rhs": rhs_simplified,
            "canonical_text": canonical_text,
            "sympy_repr": sp.srepr(rhs_simplified),
            "symbols": symbol_details,
        }
    except Exception as e:
        return {
            "raw": raw_eq,
            "cleaned": cleaned,
            "is_valid": False,
            "error": str(e),
            "lhs": None,
            "rhs": None,
            "canonical_text": cleaned,
            "sympy_repr": None,
            "symbols": [],
        }


def normalize_equation_symbols(parsed_eq: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize variable and parameter names into canonical positional symbols:
    - Primary LHS state variable (e.g. x_next or y_next) -> S_0_next, and its base x/y -> S_0
    - Other state-like symbols -> S_1, S_2, ...
    - Memory/leader symbols -> M_0, M_1, ...
    - Parameters/coefficients -> P_0, P_1, ...
    """
    if not parsed_eq.get("is_valid") or parsed_eq["lhs"] is None or parsed_eq["rhs"] is None:
        return parsed_eq

    lhs = parsed_eq["lhs"]
    rhs = parsed_eq["rhs"]

    mapping: Dict[sp.Symbol, sp.Symbol] = {}
    lhs_syms = list(lhs.free_symbols)
    state_idx = 0

    if len(lhs_syms) == 1:
        lhs_sym = lhs_syms[0]
        lhs_name = str(lhs_sym)
        if lhs_name.endswith("_next"):
            base_name = lhs_name[:-5]
            mapping[lhs_sym] = sp.Symbol("S_0_next", real=True)
            base_sym = sp.Symbol(base_name, real=True)
            if base_sym in rhs.free_symbols:
                mapping[base_sym] = sp.Symbol("S_0", real=True)
            state_idx = 1
        else:
            mapping[lhs_sym] = sp.Symbol("S_0", real=True)
            state_idx = 1

    # Classify remaining RHS symbols deterministically by order of appearance in sstr(rhs)
    rhs_str = sp.sstr(rhs)
    remaining = [s for s in rhs.free_symbols if s not in mapping]
    remaining.sort(key=lambda s: rhs_str.find(str(s)))

    mem_idx = 0
    param_idx = 0
    for sym in remaining:
        role, _ = classify_symbol_role(str(sym))
        if role == "State variable":
            mapping[sym] = sp.Symbol(f"S_{state_idx}", real=True)
            state_idx += 1
        elif role == "Memory":
            mapping[sym] = sp.Symbol(f"M_{mem_idx}", real=True)
            mem_idx += 1
        else:
            mapping[sym] = sp.Symbol(f"P_{param_idx}", real=True)
            param_idx += 1

    norm_lhs = sp.simplify(lhs.subs(mapping))
    norm_rhs = sp.simplify(rhs.subs(mapping))

    return {
        **parsed_eq,
        "normalized_lhs": norm_lhs,
        "normalized_rhs": norm_rhs,
        "normalized_text": f"{sp.sstr(norm_lhs)} = {sp.sstr(norm_rhs)}",
        "symbol_mapping": {str(k): str(v) for k, v in mapping.items()},
    }


def check_algebraic_equivalence(parsed_a: Dict[str, Any], parsed_b: Dict[str, Any]) -> Tuple[bool, float, str]:
    """
    Check if two parsed equations are algebraically equivalent up to consistent
    variable and parameter renaming using SymPy.
    Returns (is_equivalent, similarity_score, explanation).
    """
    if not parsed_a.get("is_valid") or not parsed_b.get("is_valid"):
        return False, 0.0, "One or both equations could not be parsed by SymPy."

    norm_a = normalize_equation_symbols(parsed_a)
    norm_b = normalize_equation_symbols(parsed_b)

    rhs_a = norm_a["normalized_rhs"]
    rhs_b = norm_b["normalized_rhs"]

    # 1. Direct normalized check
    try:
        if sp.simplify(rhs_a - rhs_b) == 0:
            return True, 1.0, "Algebraically identical after canonical variable and parameter normalization."
    except Exception:
        pass

    # 2. Permutation-based bijection check on raw RHS symbols (if arity matches and <= 6 symbols)
    raw_a = parsed_a["rhs"]
    raw_b = parsed_b["rhs"]
    syms_a = sorted(raw_a.free_symbols, key=str)
    syms_b = sorted(raw_b.free_symbols, key=str)

    if len(syms_a) == len(syms_b) and 0 < len(syms_a) <= 6:
        # Prune permutations by checking node-type counts first
        if _ast_signature(raw_a) == _ast_signature(raw_b):
            for perm in itertools.permutations(syms_b):
                sub_map = dict(zip(syms_a, perm))
                try:
                    if sp.simplify(raw_a.subs(sub_map) - raw_b) == 0:
                        return (
                            True,
                            1.0,
                            f"Algebraically equivalent under symbol bijection { {str(k): str(v) for k, v in sub_map.items()} }.",
                        )
                except Exception:
                    continue

    # 3. Structural AST similarity fallback when not strictly equivalent
    ast_sim = compute_ast_similarity(rhs_a, rhs_b)
    return False, ast_sim, f"Not algebraically equivalent (SymPy AST structural similarity: {ast_sim:.2f})."


def _ast_signature(expr: sp.Expr) -> Counter:
    """Return a multiset of SymPy AST node types (ignoring concrete symbol names)."""
    counts: Counter = Counter()
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Symbol):
            counts["Symbol"] += 1
        elif isinstance(node, sp.Number):
            counts["Number"] += 1
        else:
            counts[type(node).__name__] += 1
    return counts


def compute_ast_similarity(expr_a: sp.Expr, expr_b: sp.Expr) -> float:
    """Compute multiset Jaccard similarity over SymPy AST node types."""
    sig_a = _ast_signature(expr_a)
    sig_b = _ast_signature(expr_b)
    all_keys = set(sig_a.keys()).union(sig_b.keys())
    if not all_keys:
        return 0.0
    intersection = sum(min(sig_a[k], sig_b[k]) for k in all_keys)
    union = sum(max(sig_a[k], sig_b[k]) for k in all_keys)
    return round(intersection / union, 4) if union > 0 else 0.0
