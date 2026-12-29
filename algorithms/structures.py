"""Hash tables, B-tree insertion and external merge sort planning."""

from __future__ import annotations

import bisect
import copy
import math
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------

HASH_FUNCTIONS = ("division", "multiplication")
HASH_LABELS = {"division": "División: h(k) = k mod m", "multiplication": "Multiplicación: h(k) = ⌊m · frac(k·A)⌋"}
STRATEGIES = ("chaining", "linear", "quadratic")
STRATEGY_LABELS = {
    "chaining": "Encadenamiento",
    "linear": "Sondeo lineal",
    "quadratic": "Sondeo cuadrático",
}
KNUTH_A = 0.6180339887498949


def hash_index(key: int, m: int, hash_fn: str) -> int:
    if hash_fn == "division":
        return key % m
    if hash_fn == "multiplication":
        return int(math.floor(((key * KNUTH_A) % 1.0) * m))
    raise ValueError(hash_fn)


def _probe_offset(strategy: str, i: int) -> int:
    if strategy == "linear":
        return i
    if strategy == "quadratic":
        return i * i
    raise ValueError(strategy)


def simulate_hash(keys: list[int], m: int, hash_fn: str, strategy: str) -> dict:
    """Insert unique keys in order and measure successful-search probes."""
    unique: list[int] = []
    duplicates: list[int] = []
    for key in keys:
        if key in unique:
            duplicates.append(key)
        else:
            unique.append(key)

    result: dict = {
        "m": m,
        "hash_fn": hash_fn,
        "strategy": strategy,
        "keys": unique,
        "duplicates": duplicates,
        "rejected": [],
        "m": m,
    }
    if strategy == "chaining":
        buckets: list[list[int]] = [[] for _ in range(m)]
        probes_insert: list[int] = []
        key_info: list[dict] = []
        collisions = 0
        for key in unique:
            idx = hash_index(key, m, hash_fn)
            if buckets[idx]:
                collisions += 1
            buckets[idx].append(key)
            probes = len(buckets[idx])
            probes_insert.append(probes)
            key_info.append({"key": key, "home": idx, "probes": probes, "occupied": len(buckets[idx]) > 1})
        # successful search probes equal the position inside the chain
        probes_lookup = []
        for idx, chain in enumerate(buckets):
            for pos, key in enumerate(chain, start=1):
                probes_lookup.append(pos)
        n = len(unique)
        result.update(
            {
                "buckets": buckets,
                "occupancy": [len(b) for b in buckets],
                "key_info": key_info,
                "probes_insert": probes_insert,
                "avg_probe": (sum(probes_lookup) / n) if n else 0.0,
                "avg_insert_probe": (sum(probes_insert) / n) if n else 0.0,
                "max_probe": max(probes_lookup) if probes_lookup else 0,
                "collisions": collisions,
                "inserted": n,
            }
        )
    else:
        table: list[int | None] = [None] * m
        key_info = []
        collisions = 0
        rejected: list[int] = []
        for key in unique:
            base = hash_index(key, m, hash_fn)
            placed = False
            for i in range(m):
                idx = (base + _probe_offset(strategy, i)) % m
                if table[idx] is None:
                    table[idx] = key
                    probes = i + 1
                    if probes > 1:
                        collisions += 1
                    key_info.append({"key": key, "home": base, "slot": idx, "probes": probes})
                    placed = True
                    break
                if table[idx] == key:
                    placed = True
                    break
            if not placed:
                rejected.append(key)
        # measure successful lookups using the same probe sequence
        probes_lookup = []
        for info in key_info:
            key = info["key"]
            base = info["home"]
            found_at = None
            for i in range(m):
                idx = (base + _probe_offset(strategy, i)) % m
                if table[idx] == key:
                    found_at = i + 1
                    break
                if table[idx] is None:
                    break
            if found_at is not None:
                info["probes"] = found_at
                probes_lookup.append(found_at)
        n = len(key_info)
        probes_insert = [k["probes"] for k in key_info]
        result.update(
            {
                "table": table,
                "key_info": key_info,
                "probes_insert": probes_insert,
                "avg_probe": (sum(probes_lookup) / n) if n else 0.0,
                "avg_insert_probe": (sum(probes_insert) / n) if n else 0.0,
                "max_probe": max(probes_lookup) if probes_lookup else 0,
                "collisions": collisions,
                "inserted": n,
                "rejected": rejected,
            }
        )
    n = result["inserted"]
    result["load"] = n / m if m else 0.0
    return result


# ---------------------------------------------------------------------------
# B-tree
# ---------------------------------------------------------------------------

@dataclass
class BNode:
    keys: list[int] = field(default_factory=list)
    children: list["BNode"] = field(default_factory=list)
    leaf: bool = True


def _split_btree_node(node: BNode, m: int, events: list[str]) -> tuple[int, BNode]:
    old_keys = list(node.keys)
    mid = len(old_keys) // 2
    promoted = old_keys[mid]
    right_keys = old_keys[mid + 1:]
    left_keys = old_keys[:mid]
    if node.leaf:
        right = BNode(keys=right_keys, children=[], leaf=True)
        node.keys = left_keys
        node.children = []
    else:
        right_children = node.children[mid + 1:]
        left_children = node.children[: mid + 1]
        right = BNode(keys=right_keys, children=right_children, leaf=False)
        node.keys = left_keys
        node.children = left_children
    events.append(f"Overflow en {old_keys}: se parte y sube {promoted}.")
    return promoted, right


def _insert_btree(node: BNode, key: int, m: int, events: list[str]) -> tuple[tuple[int, BNode] | None, bool]:
    """Returns ((promoted, new_right) | None, inserted_flag)."""
    max_keys = m - 1
    if node.leaf:
        if key in node.keys:
            return None, False
        bisect.insort(node.keys, key)
        if len(node.keys) > max_keys:
            return _split_btree_node(node, m, events), True
        return None, True
    idx = bisect.bisect_right(node.keys, key)
    if idx > 0 and node.keys[idx - 1] == key:
        return None, False
    res, inserted = _insert_btree(node.children[idx], key, m, events)
    if not inserted:
        return None, False
    if res is not None:
        promoted, right = res
        node.keys.insert(idx, promoted)
        node.children.insert(idx + 1, right)
        if len(node.keys) > max_keys:
            return _split_btree_node(node, m, events), True
    return None, True


def btree_history(keys: list[int], m: int) -> list[dict]:
    """Insertion snapshots. Entry 0 is the empty tree; entry i has keys[:i]."""
    history: list[dict] = [{"root": None, "events": [], "splits": 0, "key": None, "inserted": False}]
    root: BNode | None = None
    splits_total = 0
    seen: set[int] = set()
    for key in keys:
        if root is not None:
            root = copy.deepcopy(root)
        local_events: list[str] = []
        if key in seen:
            inserted = False
            local_events.append(f"La clave {key} ya existe: no se inserta de nuevo.")
        else:
            seen.add(key)
            if root is None:
                root = BNode(keys=[key], children=[], leaf=True)
                inserted = True
            else:
                res, inserted = _insert_btree(root, key, m, local_events)
                if res is not None:
                    promoted, right = res
                    root = BNode(keys=[promoted], children=[root, right], leaf=False)
                    local_events.append(f"La raíz se parte: nueva raíz con {promoted}.")
        splits_total += sum(1 for ev in local_events if ev.startswith("Overflow"))
        history.append(
            {
                "root": copy.deepcopy(root),
                "events": local_events,
                "splits": splits_total,
                "key": key,
                "inserted": inserted,
            }
        )
    return history


def validate_btree(root: BNode | None, m: int) -> tuple[bool, list[str], dict]:
    """Check B-tree order properties (keys, children, balance)."""
    errors: list[str] = []
    min_keys = math.ceil(m / 2) - 1
    max_keys = m - 1
    leaf_depths: set[int] = set()
    stats = {"nodes": 0, "keys": 0, "height": 0}

    def walk(node: BNode, depth: int, is_root: bool) -> None:
        stats["nodes"] += 1
        stats["keys"] += len(node.keys)
        stats["height"] = max(stats["height"], depth + 1)
        if node.keys != sorted(node.keys):
            errors.append("Claves desordenadas en un nodo.")
        if len(set(node.keys)) != len(node.keys):
            errors.append("Claves duplicadas en un nodo.")
        if len(node.keys) > max_keys:
            errors.append("Nodo con demasiadas claves.")
        if not is_root and len(node.keys) < min_keys:
            errors.append("Nodo con menos claves que el mínimo.")
        if is_root and not node.leaf and len(node.keys) < 1:
            errors.append("Raíz interna sin claves.")
        if node.leaf:
            if node.children:
                errors.append("Nodo hoja con hijos.")
            leaf_depths.add(depth)
        else:
            if len(node.children) != len(node.keys) + 1:
                errors.append("Cantidad de hijos inconsistente.")
            for child in node.children:
                walk(child, depth + 1, False)
            # ordering between subtrees and separator keys
            for i in range(len(node.children) - 1):
                if node.children[i].keys and node.keys[i] <= max(node.children[i].keys):
                    errors.append("Separador menor o igual que el subárbol izquierdo.")
                if node.children[i + 1].keys and node.keys[i] >= min(node.children[i + 1].keys):
                    errors.append("Separador mayor o igual que el subárbol derecho.")

    if root is None:
        return True, [], stats
    walk(root, 0, True)
    if len(leaf_depths) > 1:
        errors.append("Las hojas no están al mismo nivel.")
    return len(errors) == 0, errors, stats


def btree_layout(root: BNode | None, m: int) -> dict:
    """In-order layout: leaves evenly spaced, parents centered above children."""
    if root is None:
        return {"nodes": [], "edges": [], "height": 0, "n_nodes": 0, "n_keys": 0}
    leaf_counter = [0]
    nodes: list[dict] = []
    edges: list[dict] = []
    leaf_spacing = max(1.75, 0.8 + (m - 1) * 0.62)

    def assign(node: BNode, depth: int) -> float:
        if node.leaf:
            x = leaf_counter[0] * leaf_spacing
            leaf_counter[0] += 1
        else:
            xs = [assign(child, depth + 1) for child in node.children]
            x = sum(xs) / len(xs)
        node._x = x  # type: ignore[attr-defined]
        node._depth = depth  # type: ignore[attr-defined]
        return x

    assign(root, 0)

    def collect(node: BNode) -> None:
        x = node._x  # type: ignore[attr-defined]
        depth = node._depth  # type: ignore[attr-defined]
        nodes.append({"x": x, "depth": depth, "keys": list(node.keys), "leaf": node.leaf})
        for child in node.children:
            cx = child._x  # type: ignore[attr-defined]
            cd = child._depth  # type: ignore[attr-defined]
            edges.append({"x0": x, "y0": depth, "x1": cx, "y1": cd})
            collect(child)

    collect(root)
    return {
        "nodes": nodes,
        "edges": edges,
        "height": max(n["depth"] for n in nodes) + 1,
        "n_nodes": len(nodes),
        "n_keys": sum(len(n["keys"]) for n in nodes),
        "leaf_count": leaf_counter[0],
    }


# ---------------------------------------------------------------------------
# External merge sort
# ---------------------------------------------------------------------------

def external_sort_plan(n_records: int, m_buffer: int) -> dict:
    """Simplified external merge sort model.

    - Runs of at most M records are generated in memory: 2N record transfers.
    - Each merge pass uses fan-in M-1 and transfers 2N records (read + write).
    """
    m_buffer = int(m_buffer)
    n_records = int(n_records)
    fan_in = m_buffer - 1
    runs = math.ceil(n_records / m_buffer)
    runs_per_pass = [runs]
    while runs > 1:
        runs = math.ceil(runs / fan_in)
        runs_per_pass.append(runs)
    passes = len(runs_per_pass) - 1
    generation = 2 * n_records
    merge = 2 * n_records * passes
    total = generation + merge
    return {
        "n": n_records,
        "m": m_buffer,
        "fan_in": fan_in,
        "initial_runs": runs_per_pass[0],
        "runs_per_pass": runs_per_pass,
        "passes": passes,
        "generation_io": generation,
        "merge_io": merge,
        "total_io": total,
        "formula": r"2N\left(1+\left\lceil \log_{M-1}\left\lceil \frac{N}{M}\right\rceil \right\rceil\right)",
        "saved_last_write": n_records if passes > 0 else 0,
    }
