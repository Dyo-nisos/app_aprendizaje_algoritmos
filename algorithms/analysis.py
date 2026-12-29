"""Asymptotic growth, Big-O witnesses and recurrence helpers."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

# ---------------------------------------------------------------------------
# Function catalogue for the "race" and the "limit" lab
# ---------------------------------------------------------------------------

RACE_FUNCTIONS: list[dict] = [
    {"key": "log", "label": "log₂ n", "short": "log n", "color": "#7C8F3E"},
    {"key": "sqrt", "label": "√n", "short": "√n", "color": "#4F8A8B"},
    {"key": "n", "label": "n", "short": "n", "color": "#3F6FB6"},
    {"key": "nlog", "label": "n log₂ n", "short": "n log n", "color": "#0E6B5C"},
    {"key": "n2", "label": "n²", "short": "n²", "color": "#F0A22E"},
    {"key": "n3", "label": "n³", "short": "n³", "color": "#DE5F43"},
    {"key": "2n", "label": "2ⁿ", "short": "2ⁿ", "color": "#7557A6"},
    {"key": "fact", "label": "n!", "short": "n!", "color": "#C7789A"},
]


def race_value(key: str, n: int | float) -> float:
    if key == "log":
        return math.log2(n)
    if key == "sqrt":
        return math.sqrt(n)
    if key == "n":
        return float(n)
    if key == "nlog":
        return n * math.log2(n)
    if key == "n2":
        return float(n) ** 2
    if key == "n3":
        return float(n) ** 3
    if key == "2n":
        return float(2 ** int(n))
    if key == "fact":
        return float(math.factorial(int(n)))
    raise KeyError(key)


def race_series(key: str, n_max: int) -> tuple[list[int], list[float]]:
    xs = list(range(1, n_max + 1))
    ys = [race_value(key, n) for n in xs]
    return xs, ys


# ---------------------------------------------------------------------------
# Big-O witness lab
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BigOPreset:
    key: str
    label: str
    f_latex: str
    g_latex: str
    f_fn: Callable[[float], float]
    g_fn: Callable[[float], float]
    leading_ratio: float
    g_label: str


BIG_O_PRESETS: list[BigOPreset] = [
    BigOPreset(
        "quad",
        "3n² + 5n + 2  vs  n²",
        r"f(n) = 3n^2 + 5n + 2",
        r"g(n) = n^2",
        lambda n: 3 * n * n + 5 * n + 2,
        lambda n: n * n,
        3.0,
        "n²",
    ),
    BigOPreset(
        "half",
        "0,5n² + 100n  vs  n²",
        r"f(n) = 0{,}5n^2 + 100n",
        r"g(n) = n^2",
        lambda n: 0.5 * n * n + 100 * n,
        lambda n: n * n,
        0.5,
        "n²",
    ),
    BigOPreset(
        "nlog",
        "2n log₂ n + n  vs  n log₂ n",
        r"f(n) = 2n\log_2 n + n",
        r"g(n) = n\log_2 n",
        lambda n: 2 * n * math.log2(max(n, 1)) + n,
        lambda n: n * math.log2(max(n, 1)),
        2.0,
        "n log n",
    ),
    BigOPreset(
        "linear",
        "5n + 40  vs  n",
        r"f(n) = 5n + 40",
        r"g(n) = n",
        lambda n: 5 * n + 40,
        lambda n: n,
        5.0,
        "n",
    ),
    BigOPreset(
        "cubic",
        "n³ + 10n²  vs  n³",
        r"f(n) = n^3 + 10n^2",
        r"g(n) = n^3",
        lambda n: n**3 + 10 * n**2,
        lambda n: n**3,
        1.0,
        "n³",
    ),
]

PRESET_BY_KEY = {p.key: p for p in BIG_O_PRESETS}
WITNESS_SCAN_MAX = 4000


def _holds(preset: BigOPreset, c: float, n0: int, upper: int = WITNESS_SCAN_MAX) -> bool:
    for n in range(n0, upper + 1):
        if preset.f_fn(n) > c * preset.g_fn(n) + 1e-9:
            return False
    return True


def witness_status(preset: BigOPreset, c: float, n0: int) -> dict:
    """Check a concrete (c, n0) pair for f(n) <= c g(n), for all n >= n0."""
    n_check = max(WITNESS_SCAN_MAX, n0 + 200)
    # A witness must also work beyond the scanned range: check the leading ratio.
    if c <= preset.leading_ratio + 1e-12:
        valid = False
        reason = "c debe ser mayor que el coeficiente principal de f(n); si es igual o menor, la desigualdad falla para n grande."
        needed_n0 = None
    else:
        needed_n0 = None
        for cand in range(1, n_check):
            if _holds(preset, c, cand, upper=n_check):
                needed_n0 = cand
                break
        valid = n0 >= (needed_n0 or 1) and _holds(preset, c, n0, upper=n_check)
        reason = ""
    # smallest half-step c that can ever work, for feedback
    min_c = None
    step = 0.25
    k = 1
    while k * step <= 12.0 + 1e-9:
        cc = round(k * step, 2)
        if cc > preset.leading_ratio + 1e-12:
            if any(_holds(preset, cc, cand, upper=n_check) for cand in range(1, min(n_check, 600))):
                min_c = cc
                break
        k += 1
    return {
        "valid": valid,
        "needed_n0": needed_n0,
        "min_c": min_c,
        "reason": reason,
        "n_check": n_check,
    }


def witness_series(preset: BigOPreset, c: float, n0: int, x_max: int) -> dict:
    xs = list(range(1, x_max + 1))
    f = [preset.f_fn(n) for n in xs]
    cg = [c * preset.g_fn(n) for n in xs]
    inside_viol = [n for n in range(n0, x_max + 1) if preset.f_fn(n) > c * preset.g_fn(n) + 1e-9]
    before_viol = [n for n in range(1, n0) if preset.f_fn(n) > c * preset.g_fn(n) + 1e-9]
    return {"x": xs, "f": f, "cg": cg, "inside_viol": inside_viol, "before_viol": before_viol}


# ---------------------------------------------------------------------------
# Limit lab
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LimitFunction:
    key: str
    label: str
    latex: str
    rank: int
    value: Callable[[float], float]


LIMIT_FUNCTIONS: list[LimitFunction] = [
    LimitFunction("log", "log₂ n", r"\log_2 n", 1, lambda n: math.log2(n)),
    LimitFunction("sqrt", "√n", r"\sqrt{n}", 2, lambda n: math.sqrt(n)),
    LimitFunction("n", "n", r"n", 3, lambda n: n),
    LimitFunction("nlog", "n log₂ n", r"n\log_2 n", 4, lambda n: n * math.log2(n)),
    LimitFunction("n2", "n²", r"n^2", 5, lambda n: n * n),
    LimitFunction("twon2", "2n² + n", r"2n^2 + n", 5, lambda n: 2 * n * n + n),
    LimitFunction("n3", "n³", r"n^3", 6, lambda n: n**3),
    LimitFunction("2n", "2ⁿ", r"2^n", 7, lambda n: float(2.0**n)),
    LimitFunction("fact", "n!", r"n!", 8, lambda n: math.exp(math.lgamma(n + 1))),
]

LIMIT_BY_KEY = {f.key: f for f in LIMIT_FUNCTIONS}


def classify_limit(f_key: str, g_key: str) -> dict:
    f = LIMIT_BY_KEY[f_key]
    g = LIMIT_BY_KEY[g_key]
    if f.rank < g.rank:
        kind = "little-o"
        limit_label = "0"
        limit_val = 0.0
        relation = f"f(n) = o(g(n))"
        detail = f"{f.label} crece más lento que {g.label}. Por eso f = O(g), pero f ≠ Ω(g)."
        theta = None
    elif f.rank > g.rank:
        kind = "little-omega"
        limit_label = "∞"
        limit_val = math.inf
        relation = "f(n) = ω(g(n))"
        detail = f"{g.label} = o({f.label}): f crece más rápido que g. Por eso f = Ω(g), pero f ≠ O(g)."
        theta = None
    else:
        # Same growth family: the limit is a positive constant.
        n_big = 10**6
        limit_val = f.value(n_big) / g.value(n_big)
        limit_label = f"{limit_val:.4g}"
        kind = "theta"
        relation = f"f(n) = Θ(g(n))"
        detail = f"El cociente tiende a {limit_label} (> 0 y finito): ambas funciones crecen al mismo ritmo."
        theta = g.label
    # small-n ratio table for display
    rows = []
    for n in (10, 20, 40, 80):
        rows.append((n, f.value(n) / g.value(n)))
    xs = list(range(2, 81))
    ratios = [f.value(n) / g.value(n) for n in xs]
    return {
        "kind": kind,
        "limit_label": limit_label,
        "limit_val": limit_val,
        "relation": relation,
        "detail": detail,
        "theta": theta,
        "table": rows,
        "x": xs,
        "ratios": ratios,
        "f": f,
        "g": g,
    }


# ---------------------------------------------------------------------------
# Recurrences: Master Theorem
# ---------------------------------------------------------------------------

def master_analysis(a: int, b: int, d: float, h: int) -> dict:
    """Analyse T(n) = a T(n/b) + Theta(n^d) for n = b^h and T(1) = 1."""
    a = int(a)
    b = int(b)
    h = int(h)
    d = float(d)
    n = b**h
    alpha = math.log(a, b) if a > 0 else 0.0
    tol = 1e-9
    sup = {"2": "²", "3": "³"}

    def pow_text(exp: float) -> str:
        if abs(exp - round(exp)) <= tol:
            e = int(round(exp))
            if e == 1:
                return "n"
            return f"n{sup.get(str(e), '^' + str(e))}"
        pretty = f"{exp:.3f}".rstrip("0").rstrip(".")
        return f"n^{pretty}"

    def pow_latex(exp: float) -> str:
        if abs(exp - round(exp)) <= tol:
            e = int(round(exp))
            return "n" if e == 1 else f"n^{{{e}}}"
        pretty = f"{exp:.3f}".rstrip("0").rstrip(".")
        return f"n^{{{pretty}}}"

    if d < alpha - tol:
        case = 1
        theta = f"Θ({pow_text(alpha)})"
        theta_latex = rf"\Theta({pow_latex(alpha)})"
        balance = "Las hojas dominan el costo."
    elif abs(d - alpha) <= tol:
        case = 2
        if abs(d) <= tol:
            theta = "Θ(log n)"
            theta_latex = r"\Theta(\log n)"
        else:
            theta = f"Θ({pow_text(d)} log n)"
            theta_latex = rf"\Theta({pow_latex(d)}\log n)"
        balance = "Todos los niveles cuestan lo mismo: aparece el factor log n."
    else:
        case = 3
        theta = f"Θ({pow_text(d)})"
        theta_latex = rf"\Theta({pow_latex(d)})"
        balance = "La raíz domina el costo."
    level_costs: list[float] = []
    nodes_per_level: list[int] = []
    sizes_per_level: list[float] = []
    work_per_node: list[float] = []
    for k in range(h + 1):
        nodes = a**k
        size = n / (b**k)
        wpn = float(size) ** d if d != 0 else 1.0
        level_costs.append(nodes * wpn)
        nodes_per_level.append(nodes)
        sizes_per_level.append(float(size))
        work_per_node.append(wpn)
    exact = sum(level_costs)
    leaves = a**h
    nd = float(n) ** d if d != 0 else 1.0
    return {
        "a": a,
        "b": b,
        "d": d,
        "h": h,
        "n": n,
        "alpha": alpha,
        "alpha_latex": rf"\log_{{{b}}} {a} = {alpha:.3f}",
        "case": case,
        "theta": theta,
        "theta_latex": theta_latex,
        "balance": balance,
        "levels": level_costs,
        "nodes": nodes_per_level,
        "sizes": sizes_per_level,
        "work_per_node": work_per_node,
        "exact": exact,
        "leaves": leaves,
        "nd": nd,
        "ratio": (a / (b**d)) if d != 0 else float(a),
    }


def tree_layout(a: int, b: int, d: float, h: int, max_full_nodes: int = 150) -> dict:
    """Build node positions for the recursion tree, full or sampled by level."""
    n = b**h
    total = 0 if a == 1 else (a ** (h + 1) - 1) // (a - 1)
    if a == 0:
        total = 1
    full = (a > 0) and (total <= max_full_nodes)
    nodes: list[dict] = []
    edges: list[tuple[int, int]] = []
    if a == 1:
        full = True
        for k in range(h + 1):
            nodes.append({"id": k, "level": k, "x": 0.5, "parent": k - 1 if k > 0 else None})
            if k > 0:
                edges.append((k - 1, k))
    elif full:
        # assign leaf x positions in DFS order, parents at the mean of children
        leaf_counter = [0]

        def build(level: int, parent: int | None) -> int:
            idx = len(nodes)
            nodes.append({"id": idx, "level": level, "x": 0.0, "parent": parent})
            if parent is not None:
                edges.append((parent, idx))
            if level == h:
                nodes[idx]["x"] = float(leaf_counter[0])
                leaf_counter[0] += 1
            else:
                xs = [build(level + 1, idx) for _ in range(a)]
                nodes[idx]["x"] = sum(xs) / len(xs)
            return nodes[idx]["x"]

        build(0, None)
    else:
        for k in range(h + 1):
            count = a**k
            shown = min(count, 12)
            for j in range(shown):
                x = (j + 0.5) / shown if shown > 1 else 0.5
                nodes.append({"id": len(nodes), "level": k, "x": x, "parent": None, "shown": shown, "count": count})
    # Work per node and level share
    level_costs = [a**k * ((n / (b**k)) ** d if d != 0 else 1.0) for k in range(h + 1)]
    total_cost = sum(level_costs) or 1.0
    for node in nodes:
        k = node["level"]
        node["size"] = n / (b**k)
        node["wpn"] = float(node["size"]) ** d if d != 0 else 1.0
        node["share"] = level_costs[k] / total_cost
        node["level_nodes"] = a**k
        node["count"] = a**k
        node["shown"] = min(a**k, 12) if not full else a**k
    max_share = max((nd["share"] for nd in nodes), default=1.0) or 1.0
    for node in nodes:
        node["intensity"] = node["share"] / max_share
    if full:
        xs = [nd["x"] for nd in nodes]
        xmin, xmax = min(xs), max(xs)
        span = xmax - xmin
        for node in nodes:
            node["x_plot"] = 0.06 + 0.88 * ((node["x"] - xmin) / span) if span > 0 else 0.5
    else:
        # Sampled levels are already laid out symmetrically around 0.5.
        for node in nodes:
            node["x_plot"] = 0.06 + 0.88 * node["x"]
    return {
        "nodes": nodes,
        "edges": edges,
        "full": full,
        "total": total,
        "level_costs": level_costs,
        "total_cost": total_cost,
        "h": h,
        "n": n,
    }


def substitution_state(a: int, b: int, d: float, h: int, k: int) -> dict:
    """Expanded recurrence after k substitutions, with n = b^h and T(1) = 1."""
    a = int(a)
    b = int(b)
    h = int(h)
    k = int(k)
    n = b**h
    expanded: list[float] = []
    for i in range(k):
        size = n / (b**i)
        expanded.append((a**i) * (float(size) ** d if d != 0 else 1.0))
    remaining_size = n / (b**k)
    pending = a**k
    # LaTeX expansion
    if k == 0:
        latex = rf"T({n}) = T({n})"
    else:
        terms: list[str] = []
        for i in range(k):
            coeff = a**i
            size = n // (b**i)
            if i == 0:
                term = f"({size})^{{{d:g}}}" if d != 1 else f"({size})"
            else:
                cpart = "" if coeff == 1 else f"{coeff}\\,"
                if d == 0:
                    term = f"{coeff}" if coeff != 1 else "1"
                elif d == 1:
                    term = f"{cpart}({size})"
                else:
                    term = f"{cpart}({size})^{{{d:g}}}"
            terms.append(term)
        pending_term = f"{pending}\\,T({remaining_size:g})" if pending != 1 else f"T({remaining_size:g})"
        latex = rf"T({n}) = {pending_term} + " + " + ".join(terms)
        if k == h:
            total = sum(expanded) + pending
            # show compact total as well
            latex += rf" = {total:g}"
    return {
        "k": k,
        "a": a,
        "b": b,
        "d": d,
        "h": h,
        "n": n,
        "expanded": expanded,
        "accumulated": sum(expanded),
        "pending": pending,
        "remaining_size": remaining_size,
        "latex": latex,
    }
