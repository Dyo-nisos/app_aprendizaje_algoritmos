"""Graph traversal, shortest paths, minimum spanning trees and topological sort."""

from __future__ import annotations

import math
from collections import deque
from typing import Iterable

import networkx as nx

EdgeW = tuple[str, str, float]
EdgeU = tuple[str, str]

# ---------------------------------------------------------------------------
# Presets
# ---------------------------------------------------------------------------

BFS_PRESETS: dict[str, dict] = {
    "red": {
        "label": "Red de 8 nodos",
        "nodes": list("ABCDEFGH"),
        "edges": [("A", "B"), ("A", "C"), ("B", "D"), ("B", "E"), ("C", "F"), ("E", "G"), ("F", "G"), ("D", "H")],
    },
    "atajos": {
        "label": "Red con atajos",
        "nodes": list("ABCDEFG"),
        "edges": [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("C", "E"), ("D", "F"), ("E", "F"), ("E", "G"), ("F", "G")],
    },
    "rejilla": {
        "label": "Rejilla 3 × 3",
        "nodes": list("ABCDEFGHI"),
        "edges": [("A", "B"), ("B", "C"), ("D", "E"), ("E", "F"), ("G", "H"), ("H", "I"),
                  ("A", "D"), ("D", "G"), ("B", "E"), ("E", "H"), ("C", "F"), ("F", "I")],
    },
}

DIJKSTRA_PRESETS: dict[str, dict] = {
    "ciudad": {
        "label": "Red urbana (pesos positivos)",
        "nodes": list("ABCDEF"),
        "edges": [("A", "B", 4), ("A", "C", 2), ("C", "B", 1), ("B", "D", 5), ("C", "D", 8),
                  ("C", "E", 10), ("D", "E", 2), ("D", "F", 6), ("E", "F", 3)],
        "start": "A",
    },
    "negativa": {
        "label": "Arista negativa (sin ciclo negativo)",
        "nodes": ["S", "A", "B", "C"],
        "edges": [("S", "A", 2), ("S", "B", 3), ("B", "A", -2), ("A", "C", 1), ("B", "C", 5)],
        "start": "S",
    },
    "ciclo": {
        "label": "Ciclo negativo alcanzable",
        "nodes": ["S", "A", "B", "C"],
        "edges": [("S", "A", 1), ("A", "B", -2), ("B", "A", -1), ("A", "C", 4)],
        "start": "S",
    },
}

MST_PRESETS: dict[str, dict] = {
    "red": {
        "label": "Red de 7 nodos",
        "nodes": list("ABCDEFG"),
        "edges": [("A", "B", 4), ("A", "C", 3), ("B", "C", 2), ("B", "D", 5), ("C", "D", 6),
                  ("C", "E", 7), ("D", "E", 4), ("D", "F", 8), ("E", "F", 3), ("E", "G", 9), ("F", "G", 4)],
        "start": "A",
    },
    "puente": {
        "label": "Cinco nodos en cadena",
        "nodes": list("ABCDEF"),
        "edges": [("A", "B", 1), ("B", "C", 2), ("C", "D", 3), ("D", "E", 4), ("E", "F", 5), ("A", "F", 20)],
        "start": "A",
    },
}

TOPO_PRESETS: dict[str, dict] = {
    "dag": {
        "label": "DAG de ejemplo (8 nodos)",
        "nodes": list("ABCDEFGH"),
        "edges": [("A", "C"), ("B", "C"), ("B", "D"), ("C", "E"), ("C", "F"), ("D", "F"),
                  ("E", "G"), ("F", "G"), ("F", "H")],
    },
    "ciclo": {
        "label": "¡Con ciclo! (4 nodos)",
        "nodes": list("ABCD"),
        "edges": [("A", "B"), ("B", "C"), ("C", "A"), ("C", "D")],
    },
}


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------

def _scale_positions(pos: dict, margin_x: float = 0.09, margin_y: float = 0.11) -> dict[str, tuple[float, float]]:
    if not pos:
        return {}
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    sx = (max_x - min_x) or 1.0
    sy = (max_y - min_y) or 1.0
    out: dict[str, tuple[float, float]] = {}
    for key, (x, y) in pos.items():
        out[str(key)] = (
            margin_x + (1 - 2 * margin_x) * ((x - min_x) / sx),
            margin_y + (1 - 2 * margin_y) * ((y - min_y) / sy),
        )
    return out


def circular_layout(nodes: Iterable[str]) -> dict[str, tuple[float, float]]:
    nodes = list(nodes)
    n = len(nodes)
    out: dict[str, tuple[float, float]] = {}
    for i, node in enumerate(nodes):
        angle = 2 * math.pi * i / max(n, 1) - math.pi / 2
        out[str(node)] = (0.5 + 0.38 * math.cos(angle), 0.5 + 0.38 * math.sin(angle))
    return out


def spring_layout(
    nodes: Iterable[str],
    edges: list[tuple[str, str]],
    directed: bool = False,
    seed: int = 11,
    method: str = "auto",
) -> dict[str, tuple[float, float]]:
    nodes = [str(n) for n in nodes]
    if not nodes:
        return {}
    if len(nodes) == 1:
        return {nodes[0]: (0.5, 0.5)}
    G = nx.DiGraph() if directed else nx.Graph()
    G.add_nodes_from(nodes)
    for u, v, *_ in edges:
        if str(u) in G and str(v) in G:
            G.add_edge(str(u), str(v))
    try:
        if method == "auto" and not directed and nx.is_connected(G):
            pos = nx.kamada_kawai_layout(G)
        else:
            pos = nx.spring_layout(G, seed=seed, k=1.15 / math.sqrt(len(nodes)), iterations=150)
    except Exception:
        pos = nx.spring_layout(G, seed=seed)
    return _scale_positions(pos)


def dag_layout(nodes: Iterable[str], edges: list[tuple[str, str]]) -> dict[str, tuple[float, float]]:
    nodes = [str(n) for n in nodes]
    if not nodes:
        return {}
    adj = {n: [] for n in nodes}
    indeg = {n: 0 for n in nodes}
    seen: set[tuple[str, str]] = set()
    for u, v in edges:
        u, v = str(u), str(v)
        if u in adj and v in adj and (u, v) not in seen:
            seen.add((u, v))
            adj[u].append(v)
            indeg[v] += 1
    layer = {n: 0 for n in nodes}
    queue = deque(sorted(n for n in nodes if indeg[n] == 0))
    processed = 0
    while queue:
        u = queue.popleft()
        processed += 1
        for v in sorted(adj[u]):
            layer[v] = max(layer[v], layer[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    if processed < len(nodes):
        return circular_layout(nodes)
    groups: dict[int, list[str]] = {}
    for n in nodes:
        groups.setdefault(layer[n], []).append(n)
    max_layer = max(groups) if groups else 0
    out: dict[str, tuple[float, float]] = {}
    for lv, group in groups.items():
        group = sorted(group)
        x = 0.09 + (0.82 * (lv / max_layer) if max_layer > 0 else 0.0)
        k = len(group)
        for i, node in enumerate(group):
            if k == 1:
                y = 0.5
            else:
                y = 0.12 + 0.76 * (1 - i / (k - 1))
            out[node] = (x, y)
    return out


# ---------------------------------------------------------------------------
# BFS / DFS
# ---------------------------------------------------------------------------

def _undirected_adj(nodes: list[str], edges: list[EdgeU]) -> dict[str, list[str]]:
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    for u, v in edges:
        if u in adj and v in adj and u != v:
            adj[u].append(v)
            adj[v].append(u)
    for n in adj:
        adj[n] = sorted(set(adj[n]))
    return adj


def bfs_steps(nodes: list[str], edges: list[EdgeU], start: str) -> dict:
    adj = _undirected_adj(nodes, edges)
    if start not in adj:
        return {"steps": [], "order": [], "dist": {}}
    dist = {start: 0}
    discovered = {start}
    queue: list[str] = [start]
    processed: list[str] = []
    tree: list[tuple[str, str]] = []
    steps: list[dict] = [
        {
            "visited": [], "frontier": [start], "current": None, "tree_edges": [],
            "queue": [start], "order": [], "dist": dict(dist),
            "msg": f"Inicio: encolo {start}. El recorrido avanza por niveles.",
        }
    ]
    while queue:
        u = queue.pop(0)
        processed.append(u)
        new_nodes: list[str] = []
        for v in adj[u]:
            if v not in discovered:
                discovered.add(v)
                dist[v] = dist[u] + 1
                tree.append((u, v))
                queue.append(v)
                new_nodes.append(v)
        if new_nodes:
            msg = f"Proceso {u} → descubro {', '.join(new_nodes)}. Cola: [{', '.join(queue)}]."
        else:
            msg = f"Proceso {u} → no hay vecinos nuevos. Cola: [{', '.join(queue)}]."
        steps.append(
            {
                "visited": list(processed), "frontier": list(queue), "current": u,
                "tree_edges": list(tree), "queue": list(queue), "order": list(processed),
                "dist": dict(dist), "msg": msg,
            }
        )
    missing = [n for n in nodes if n not in processed]
    if missing:
        steps.append(
            {
                "visited": list(processed), "frontier": [], "current": None, "tree_edges": list(tree),
                "queue": [], "order": list(processed), "dist": dict(dist),
                "msg": f"La cola quedó vacía. No alcanzables desde {start}: {', '.join(missing)}.",
            }
        )
    return {"steps": steps, "order": processed, "dist": dist}


def dfs_steps(nodes: list[str], edges: list[EdgeU], start: str) -> dict:
    adj = _undirected_adj(nodes, edges)
    if start not in adj:
        return {"steps": [], "order": []}
    visited: set[str] = set()
    order: list[str] = []
    tree: list[tuple[str, str]] = []
    stack: list[str] = []
    steps: list[dict] = [
        {
            "visited": [], "frontier": [], "current": None, "tree_edges": [],
            "queue": [], "order": [], "stack": [], "dist": {},
            "msg": f"Inicio: llamo a DFS({start}). La pila de recursión arranca vacía.",
        }
    ]

    def visit(u: str, parent: str | None, new_component: bool = False) -> None:
        visited.add(u)
        order.append(u)
        stack.append(u)
        if parent is not None:
            tree.append((parent, u))
        unvisited_neighbors = [v for v in adj[u] if v not in visited]
        if parent is None:
            prefix = "Nueva componente: " if new_component else ""
            if unvisited_neighbors:
                msg = f"{prefix}visito {u}. Vecinos sin visitar: {', '.join(unvisited_neighbors)} → sigo por {unvisited_neighbors[0]}."
            else:
                msg = f"{prefix}visito {u}. No tiene vecinos nuevos."
        elif unvisited_neighbors:
            msg = f"Visito {u} desde {parent}. Vecinos sin visitar: {', '.join(unvisited_neighbors)} → sigo por {unvisited_neighbors[0]}."
        else:
            msg = f"Visito {u} desde {parent}. Sin vecinos nuevos → retrocedo a {stack[-2]}."
        steps.append(
            {
                "visited": list(order), "frontier": [], "current": u,
                "tree_edges": list(tree), "queue": [], "order": list(order),
                "stack": list(stack), "dist": {},
                "msg": msg,
            }
        )
        for v in adj[u]:
            if v not in visited:
                visit(v, u)
        stack.pop()

    visit(start, None)
    for node in sorted(n for n in nodes if n not in visited):
        visit(node, None, new_component=True)
    return {"steps": steps, "order": order}


# ---------------------------------------------------------------------------
# Dijkstra / Bellman-Ford
# ---------------------------------------------------------------------------

def _edge_float(w: float) -> float:
    return float(w)


def dijkstra(nodes: list[str], edges: list[EdgeW], start: str) -> dict:
    nodes = [str(n) for n in nodes]
    if start not in nodes:
        return {"dist": {}, "prev": {}, "steps": [], "order": [], "has_negative": False}
    out: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    has_negative = False
    for u, v, w in edges:
        u, v, w = str(u), str(v), float(w)
        if u in out and v in out and u != v:
            out[u].append((v, w))
            if w < 0:
                has_negative = True
    for n in out:
        out[n].sort(key=lambda item: (item[1], item[0]))
    dist: dict[str, float] = {n: math.inf for n in nodes}
    prev: dict[str, str | None] = {n: None for n in nodes}
    dist[start] = 0.0
    finalized: set[str] = set()
    steps: list[dict] = [
        {
            "dist": dict(dist), "finalized": set(), "current": None, "relaxed": [], "changed": [],
            "msg": f"Inicializo: dist[{start}] = 0 y el resto en ∞.",
        }
    ]
    order: list[str] = []
    while True:
        candidates = [(dist[n], n) for n in nodes if n not in finalized and math.isfinite(dist[n])]
        if not candidates:
            break
        _, u = min(candidates)
        finalized.add(u)
        order.append(u)
        relaxed: list[tuple[str, str]] = []
        changed: list[str] = []
        parts: list[str] = []
        for v, w in out[u]:
            if v in finalized:
                continue
            cand = dist[u] + w
            if cand < dist[v] - 1e-12:
                dist[v] = cand
                prev[v] = u
                relaxed.append((u, v))
                changed.append(v)
                parts.append(f"{u}→{v}: {_fmt_num(cand)} < ∞ ✓" if len(parts) == 0 else f"{u}→{v}: {_fmt_num(cand)} ✓")
        if parts:
            msg = f"Finalizo {u} (dist = {_fmt_num(dist[u])}). Relajo " + "; ".join(parts) + "."
        else:
            msg = f"Finalizo {u} (dist = {_fmt_num(dist[u])}). No hay aristas salientes que mejoren distancias."
        steps.append(
            {
                "dist": dict(dist), "finalized": set(finalized), "current": u,
                "relaxed": relaxed, "changed": changed, "msg": msg,
            }
        )
    remaining = [n for n in nodes if n not in finalized]
    if remaining:
        steps.append(
            {
                "dist": dict(dist), "finalized": set(finalized), "current": None,
                "relaxed": [], "changed": [],
                "msg": f"Fin: {', '.join(remaining)} quedan con distancia ∞ (no son alcanzables desde {start}).",
            }
        )
    return {"dist": dist, "prev": prev, "steps": steps, "order": order, "has_negative": has_negative}


def bellman_ford(nodes: list[str], edges: list[EdgeW], start: str) -> dict:
    nodes = [str(n) for n in nodes]
    cleaned: list[EdgeW] = []
    for u, v, w in edges:
        u, v, w = str(u), str(v), float(w)
        if u in nodes and v in nodes and u != v:
            cleaned.append((u, v, w))
    if start not in nodes:
        return {"dist": {}, "prev": {}, "steps": [], "negative_cycle": False, "detect_edge": None}
    V = len(nodes)
    dist: dict[str, float] = {n: math.inf for n in nodes}
    prev: dict[str, str | None] = {n: None for n in nodes}
    dist[start] = 0.0
    steps: list[dict] = [
        {
            "dist": dict(dist), "finalized": set(), "current": None, "relaxed": [], "changed": [],
            "detect_edge": None,
            "msg": f"Inicializo: dist[{start}] = 0 y el resto en ∞. Haré hasta {V - 1} pasadas.",
        }
    ]
    converged_early = False
    for i in range(1, V):
        relaxed: list[tuple[str, str]] = []
        changed: list[str] = []
        for u, v, w in cleaned:
            if math.isfinite(dist[u]) and dist[u] + w < dist[v] - 1e-12:
                dist[v] = dist[u] + w
                prev[v] = u
                relaxed.append((u, v))
                changed.append(v)
        if relaxed:
            summary = ", ".join(sorted(set(changed)))
            msg = f"Pasada {i}: mejoro {summary}. " + "; ".join(f"{u}→{v}" for u, v in relaxed) + "."
        else:
            msg = f"Pasada {i}: ningún cambio. Las distancias ya convergieron: puedo cortar antes."
            converged_early = True
        steps.append(
            {
                "dist": dict(dist), "finalized": set(), "current": None, "relaxed": relaxed,
                "changed": changed, "detect_edge": None, "msg": msg,
            }
        )
        if converged_early:
            break
    # Negative-cycle detection: any edge still relaxable?
    detect_edge: tuple[str, str] | None = None
    if not converged_early:
        for u, v, w in cleaned:
            if math.isfinite(dist[u]) and dist[u] + w < dist[v] - 1e-12:
                detect_edge = (u, v)
                break
    if detect_edge is not None:
        u, v = detect_edge
        steps.append(
            {
                "dist": dict(dist), "finalized": set(), "current": None, "relaxed": [],
                "changed": [], "detect_edge": detect_edge,
                "msg": f"Pasada extra de control: la arista {u}→{v} todavía se puede relajar. Hay un ciclo negativo alcanzable desde {start}.",
            }
        )
    else:
        steps.append(
            {
                "dist": dict(dist), "finalized": set(nodes), "current": None, "relaxed": [],
                "changed": [], "detect_edge": None,
                "msg": "Control final: ninguna arista se puede relajar. No hay ciclo negativo alcanzable y las distancias son definitivas.",
            }
        )
    return {"dist": dist, "prev": prev, "steps": steps, "negative_cycle": detect_edge is not None, "detect_edge": detect_edge}


def _fmt_num(value: float) -> str:
    if math.isinf(value):
        return "∞"
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def shortest_path(prev: dict[str, str | None], start: str, target: str) -> list[str] | None:
    if target not in prev:
        return None
    path = [target]
    guard = 0
    while path[-1] != start:
        p = prev.get(path[-1])
        if p is None:
            return None
        path.append(p)
        guard += 1
        if guard > len(prev) + 2:
            return None
    return list(reversed(path))


def final_distances_table(nodes: list[str], dijkstra_res: dict, bf_res: dict) -> list[dict]:
    rows = []
    for n in nodes:
        dv = dijkstra_res.get("dist", {}).get(n, math.inf)
        bv = bf_res.get("dist", {}).get(n, math.inf)
        same = (math.isinf(dv) and math.isinf(bv)) or abs(dv - bv) < 1e-9
        rows.append({"node": n, "dijkstra": dv, "bellman_ford": bv, "same": same})
    return rows


# ---------------------------------------------------------------------------
# Prim / Kruskal
# ---------------------------------------------------------------------------

class UnionFind:
    def __init__(self, nodes: Iterable[str]):
        self.parent = {n: n for n in nodes}
        self.rank = {n: 0 for n in nodes}

    def find(self, x: str) -> str:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def prim_steps(nodes: list[str], edges: list[EdgeW], start: str) -> dict:
    nodes = [str(n) for n in nodes]
    clean: list[EdgeW] = []
    for u, v, w in edges:
        u, v, w = str(u), str(v), float(w)
        if u in nodes and v in nodes and u != v:
            clean.append((u, v, w))
    if start not in nodes or not nodes:
        return {"steps": [], "mst": [], "total": 0.0, "connected": False, "covered": set()}
    in_tree = {start}
    selected: list[EdgeW] = []
    total = 0.0
    steps: list[dict] = [
        {
            "mst": [], "chosen": None, "added": set(in_tree), "current": None,
            "rejected": [], "total": 0.0,
            "msg": f"Inicio en {start}. El árbol crece desde este nodo eligiendo la arista más barata que cruza el corte.",
        }
    ]
    components = 1
    while len(in_tree) < len(nodes):
        candidates: list[tuple[float, str, str]] = []
        for u, v, w in clean:
            if (u in in_tree) != (v in in_tree):
                inside, outside = (u, v) if u in in_tree else (v, u)
                candidates.append((w, outside, inside))
        if not candidates:
            # Disconnected graph: restart Prim from the smallest node outside the forest.
            new_start = min(n for n in nodes if n not in in_tree)
            in_tree.add(new_start)
            components += 1
            steps.append(
                {
                    "mst": list(selected), "chosen": None, "added": set(in_tree), "current": new_start,
                    "rejected": [], "total": total,
                    "msg": f"No hay aristas que crucen el corte: el grafo es desconectado. Reinicio Prim en {new_start} para sumar otra componente al bosque.",
                }
            )
            continue
        w, outside, inside = min(candidates)
        in_tree.add(outside)
        selected.append((inside, outside, w))
        total += w
        steps.append(
            {
                "mst": list(selected), "chosen": (inside, outside, w), "added": set(in_tree),
                "current": outside, "rejected": [], "total": total,
                "msg": f"Agrego {outside} con la arista {inside}–{outside} (peso {_fmt_num(w)}). Costo acumulado: {_fmt_num(total)}.",
            }
        )
    connected = len(selected) == len(nodes) - 1
    if not connected:
        steps.append(
            {
                "mst": list(selected), "chosen": None, "added": set(in_tree), "current": None,
                "rejected": [], "total": total,
                "msg": f"El grafo es desconectado: el bosque tiene {len(selected)} aristas en {components} componentes. Costo total: {_fmt_num(total)}.",
            }
        )
    return {"steps": steps, "mst": selected, "total": total, "connected": connected, "covered": in_tree}


def kruskal_steps(nodes: list[str], edges: list[EdgeW]) -> dict:
    nodes = [str(n) for n in nodes]
    clean: list[EdgeW] = []
    for u, v, w in edges:
        u, v, w = str(u), str(v), float(w)
        if u in nodes and v in nodes and u != v:
            clean.append((u, v, w))
    ordered = sorted(clean, key=lambda e: (e[2], e[0], e[1]))
    uf = UnionFind(nodes)
    selected: list[EdgeW] = []
    rejected: list[EdgeW] = []
    total = 0.0
    steps: list[dict] = [
        {
            "mst": [], "chosen": None, "current": None, "accepted": None,
            "rejected": [], "total": 0.0,
            "msg": "Ordeno las aristas de menor a mayor peso y las recorro con Union-Find.",
        }
    ]
    for u, v, w in ordered:
        if len(selected) == len(nodes) - 1:
            break
        if uf.union(u, v):
            selected.append((u, v, w))
            total += w
            accepted = True
            msg = f"Acepto {u}–{v} (peso {_fmt_num(w)}): une dos componentes distintas. Costo acumulado: {_fmt_num(total)}."
        else:
            rejected.append((u, v, w))
            accepted = False
            msg = f"Rechazo {u}–{v} (peso {_fmt_num(w)}): {u} y {v} ya están conectados; agregarla formaría un ciclo."
        steps.append(
            {
                "mst": list(selected), "chosen": (u, v, w), "current": None, "accepted": accepted,
                "rejected": list(rejected), "total": total, "msg": msg,
            }
        )
    connected = len(selected) == len(nodes) - 1 if nodes else True
    if not connected:
        steps.append(
            {
                "mst": list(selected), "chosen": None, "current": None, "accepted": None,
                "rejected": list(rejected), "total": total,
                "msg": f"Se terminaron las aristas y el grafo es desconectado: el bosque tiene {len(selected)} aristas. Costo: {_fmt_num(total)}.",
            }
        )
    return {"steps": steps, "mst": selected, "total": total, "connected": connected, "rejected": rejected}


# ---------------------------------------------------------------------------
# Topological sort (Kahn)
# ---------------------------------------------------------------------------

def topo_steps(nodes: list[str], edges: list[EdgeU]) -> dict:
    nodes = [str(n) for n in nodes]
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    indeg: dict[str, int] = {n: 0 for n in nodes}
    seen: set[tuple[str, str]] = set()
    for u, v in edges:
        u, v = str(u), str(v)
        if u in adj and v in adj and u != v and (u, v) not in seen:
            seen.add((u, v))
            adj[u].append(v)
            indeg[v] += 1
    for n in adj:
        adj[n].sort()
    queue = sorted(n for n in nodes if indeg[n] == 0)
    order: list[str] = []
    processed_edges: list[tuple[str, str]] = []
    steps: list[dict] = [
        {
            "order": [], "queue": list(queue), "indeg": dict(indeg), "current": None,
            "processed_edges": [], "blocked": [],
            "msg": f"Calculo indegrees. Cola inicial (indegree 0): [{', '.join(queue)}]." if queue else "Ningún nodo tiene indegree 0: el grafo tiene un ciclo.",
        }
    ]
    while queue:
        u = queue.pop(0)
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            processed_edges.append((u, v))
            if indeg[v] == 0:
                queue.append(v)
        msg = f"Saco {u} y lo agrego al orden. Actualizo indegrees de sus vecinos. Cola: [{', '.join(queue)}]."
        steps.append(
            {
                "order": list(order), "queue": list(queue), "indeg": dict(indeg),
                "current": u, "processed_edges": list(processed_edges), "blocked": [], "msg": msg,
            }
        )
    has_cycle = len(order) < len(nodes)
    blocked = [n for n in nodes if n not in order] if has_cycle else []
    if has_cycle:
        steps.append(
            {
                "order": list(order), "queue": [], "indeg": dict(indeg), "current": None,
                "processed_edges": list(processed_edges), "blocked": blocked,
                "msg": f"La cola se vació con {len(order)} de {len(nodes)} nodos procesados: hay un ciclo. Nodos atrapados: {', '.join(blocked)}.",
            }
        )
    else:
        steps.append(
            {
                "order": list(order), "queue": [], "indeg": dict(indeg), "current": None,
                "processed_edges": list(processed_edges), "blocked": [],
                "msg": f"Orden topológico completo: {' → '.join(order)}.",
            }
        )
    return {"steps": steps, "order": order, "has_cycle": has_cycle, "blocked": blocked}
