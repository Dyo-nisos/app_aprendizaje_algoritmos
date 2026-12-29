"""Topic 06: graph traversals, shortest paths, MST and topological order."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from algorithms import graphs
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "grafos"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

NODE_DEFAULT = "#E4EBE5"
NODE_DEFAULT_TEXT = "#3F4D45"
NODE_VISITED = T.GREEN
NODE_VISITED_TEXT = "#FFFDF8"
NODE_SOFT = "#9FD1C2"
NODE_FRONTIER = T.AMBER
NODE_FRONTIER_TEXT = T.INK
NODE_CURRENT = T.CORAL
NODE_CURRENT_TEXT = "#FFFDF8"
EDGE_LIGHT = "#D3CCBE"
EDGE_TREE = T.GREEN
EDGE_ACTIVE = T.AMBER
EDGE_BAD = T.CORAL


def _delta(key: str, delta: int, total: int) -> None:
    cur = int(st.session_state.get(key, 0))
    st.session_state[key] = max(0, min(total - 1, cur + delta))


def _step_controls(step_key: str, total: int, signature: tuple, label: str) -> int:
    sig_key = f"{step_key}_sig"
    if st.session_state.get(sig_key) != signature:
        st.session_state[sig_key] = signature
        st.session_state[step_key] = 0
    st.session_state.setdefault(step_key, 0)
    if st.session_state[step_key] > total - 1:
        st.session_state[step_key] = total - 1
    c1, c2, c3 = st.columns([0.32, 0.32, 1.36], vertical_alignment="bottom", gap="small")
    with c1:
        st.button("◀ Anterior", key=f"{step_key}_prev", on_click=_delta, args=(step_key, -1, total),
                  disabled=st.session_state[step_key] <= 0, width="stretch")
    with c2:
        st.button("Siguiente ▶", key=f"{step_key}_next", on_click=_delta, args=(step_key, 1, total),
                  disabled=st.session_state[step_key] >= total - 1, width="stretch")
    with c3:
        return int(st.slider(label, min_value=0, max_value=total - 1, step=1, key=step_key))


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and math.isnan(value):
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip()


def _parse_edges(df: pd.DataFrame, weighted: bool) -> tuple[list, list[str], list[str]]:
    edges: list = []
    warnings: list[str] = []
    for _, row in df.iterrows():
        u = _cell(row.get("u"))
        v = _cell(row.get("v"))
        if not u and not v:
            continue
        if not u or not v:
            warnings.append("Hay una fila sin origen o sin destino: se ignora.")
            continue
        if u == v:
            warnings.append(f"Autolazo {u}–{u}: se ignora.")
            continue
        if not weighted:
            edges.append((u, v))
            continue
        raw_w = row.get("w")
        if raw_w is None or (isinstance(raw_w, float) and math.isnan(raw_w)):
            warnings.append(f"Falta el peso de {u}–{v}: se ignora.")
            continue
        try:
            w = float(raw_w)
        except (TypeError, ValueError):
            warnings.append(f"Peso inválido en {u}–{v}: se ignora.")
            continue
        if math.isnan(w) or math.isinf(w):
            warnings.append(f"Peso inválido en {u}–{v}: se ignora.")
            continue
        edges.append((u, v, w))
    nodes = sorted({e[0] for e in edges} | {e[1] for e in edges})
    return edges, nodes, warnings


def _nf(weights: tuple[float, ...]) -> list[str]:
    labels = []
    for w in weights:
        if abs(w - round(w)) < 1e-9:
            labels.append(str(int(round(w))))
        else:
            labels.append(ui.sp(w, 2).rstrip("0").rstrip(","))
    return labels


def _wfmt(w: float) -> str:
    if math.isinf(w):
        return "∞"
    if abs(w - round(w)) < 1e-9:
        return str(int(round(w)))
    return ui.sp(w, 2).rstrip("0").rstrip(",")


def _graph_figure(
    pos: dict[str, tuple[float, float]],
    nodes: list[str],
    edges: list,
    node_fill: dict[str, str],
    node_text: dict[str, str] | None = None,
    edge_styles: list[dict] | None = None,
    edge_labels: list[str] | None = None,
    hover: dict[str, str] | None = None,
    directed: bool = False,
    height: int = 390,
) -> go.Figure:
    fig = go.Figure()
    node_text = node_text or {}
    edge_styles = edge_styles or [{} for _ in edges]
    for i, edge in enumerate(edges):
        u, v = edge[0], edge[1]
        if u not in pos or v not in pos:
            continue
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        sx, sy = x1 + ux * 0.048, y1 + uy * 0.048
        tx, ty = x2 - ux * 0.052, y2 - uy * 0.052
        style = edge_styles[i] if i < len(edge_styles) else {}
        color = style.get("color", EDGE_LIGHT)
        width = float(style.get("width", 1.8))
        dash = style.get("dash", "solid")
        if directed:
            fig.add_annotation(
                x=tx, y=ty, ax=sx, ay=sy, xref="x", yref="y", axref="x", ayref="y",
                showarrow=True, arrowhead=3, arrowsize=1.15, arrowwidth=width, arrowcolor=color,
                text="", standoff=0,
            )
            if dash == "dash":
                fig.add_trace(go.Scatter(x=[sx, tx], y=[sy, ty], mode="lines",
                                         line=dict(color=color, width=width, dash="dot"), hoverinfo="skip", showlegend=False))
        else:
            fig.add_trace(go.Scatter(x=[sx, tx], y=[sy, ty], mode="lines",
                                     line=dict(color=color, width=width, dash=dash), hoverinfo="skip", showlegend=False))
        if edge_labels is not None and i < len(edge_labels) and edge_labels[i] not in ("", None):
            mx, my = (x1 + x2) / 2 - uy * 0.028, (y1 + y2) / 2 + ux * 0.028
            fig.add_annotation(
                x=mx, y=my, text=str(edge_labels[i]), showarrow=False, xref="x", yref="y",
                font=dict(family=T.FONT_MONO, size=11, color="#526057"),
                bgcolor="rgba(255,253,248,.92)", bordercolor="rgba(221,214,199,.85)", borderwidth=1, borderpad=1.8,
            )
    size = 36 if len(nodes) <= 9 else 30
    label_size = 13 if len(nodes) <= 9 else 11.5
    fig.add_trace(
        go.Scatter(
            x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers",
            marker=dict(size=size, color=[node_fill.get(n, NODE_DEFAULT) for n in nodes],
                        line=dict(color="#FFFDF8", width=2.2)),
            text=[hover.get(n, n) if hover else n for n in nodes],
            hovertemplate="%{text}<extra></extra>", showlegend=False,
        )
    )
    for n in nodes:
        fig.add_annotation(
            x=pos[n][0], y=pos[n][1], text=str(n), showarrow=False, xref="x", yref="y",
            font=dict(family=T.FONT_MONO, size=label_size, color=node_text.get(n, "#425148")),
        )
    ui.base_layout(fig, height=height, showlegend=False, margin=dict(l=10, r=10, t=12, b=10))
    fig.update_xaxes(visible=False, range=[-0.04, 1.04], fixedrange=True, showgrid=False)
    fig.update_yaxes(visible=False, range=[-0.04, 1.04], fixedrange=True, showgrid=False)
    return fig


def _chips_box(label: str, items: list[str], cls: str = "", empty: str = "(vacía)") -> str:
    if items:
        chips = "".join(f'<span class="node-chip {cls}">{ui.esc(str(x))}</span>' for x in items)
    else:
        chips = f'<span class="small-muted">{empty}</span>'
    return f'<div class="queue-box"><span class="qname">{label}</span>{chips}</div>'


# ---------------------------------------------------------------------------
# Tab 1: BFS vs DFS
# ---------------------------------------------------------------------------

def _tab_traversal() -> None:
    preset_key = st.session_state.get("bfs_preset", "red")
    preset = graphs.BFS_PRESETS[preset_key]
    left, right = st.columns([0.86, 2.04], gap="large")
    with left:
        preset_key = st.selectbox("Grafo de ejemplo", options=list(graphs.BFS_PRESETS),
                                  format_func=lambda k: graphs.BFS_PRESETS[k]["label"], key="bfs_preset")
        preset = graphs.BFS_PRESETS[preset_key]
        df = pd.DataFrame(preset["edges"], columns=["u", "v"])
        edited = st.data_editor(
            df, key=f"ed_bfs_{preset_key}", num_rows="dynamic", hide_index=True, height=236, width="stretch",
            column_config={
                "u": st.column_config.TextColumn("u", width="small", required=False),
                "v": st.column_config.TextColumn("v", width="small", required=False),
            },
        )
        edges, nodes, warnings = _parse_edges(edited, weighted=False)
    if warnings:
        ui.callout("warn", " ".join(warnings[:3]))
    if not nodes:
        with right:
            ui.callout("warn", "Agregá al menos una arista (sin autolazos) para poder recorrer el grafo.")
        return
    with left:
        if "bfs_start" in st.session_state and st.session_state["bfs_start"] not in nodes:
            del st.session_state["bfs_start"]
        start = st.selectbox("Nodo inicial", options=nodes, key="bfs_start")
        algo = st.radio("Recorrido", ["BFS", "DFS"], horizontal=True, key="bfs_algo")
    if len(nodes) > 12:
        ui.callout("warn", "Hay más de 12 nodos: el dibujo puede quedar apretado. Para explorar, usá hasta 12.")
    pos = graphs.spring_layout(nodes, edges, directed=False, seed=11)
    res = graphs.bfs_steps(nodes, edges, start) if algo == "BFS" else graphs.dfs_steps(nodes, edges, start)
    steps = res["steps"]
    if not steps:
        with right:
            ui.callout("warn", "No se pudo iniciar el recorrido desde ese nodo.")
        return
    sig = (preset_key, algo, start, tuple(edges))
    with right:
        idx = _step_controls("bfs_step", len(steps), sig, "Paso del recorrido")
        step = steps[idx]
        fill, textc, hover = {}, {}, {}
        tree_set = {frozenset(e) for e in step["tree_edges"]}
        frontier = set(step.get("frontier", [])) | (set(step.get("stack", [])) if algo == "DFS" else set())
        for n in nodes:
            if step["current"] == n:
                fill[n], textc[n] = NODE_CURRENT, NODE_CURRENT_TEXT
                state = "actual"
            elif algo == "BFS" and n in frontier:
                fill[n], textc[n] = NODE_FRONTIER, NODE_FRONTIER_TEXT
                state = "en la cola"
            elif n in step["visited"]:
                fill[n], textc[n] = NODE_SOFT, NODE_DEFAULT_TEXT
                state = "visitado"
            else:
                fill[n], textc[n] = NODE_DEFAULT, NODE_DEFAULT_TEXT
                state = "sin visitar"
            extra = ""
            if algo == "BFS" and n in step.get("dist", {}):
                extra += f"<br>distancia desde {start} = {step['dist'][n]}"
            if algo == "DFS" and n in step.get("stack", []):
                extra += f"<br>en la pila de recursión (nivel {step['stack'].index(n) + 1})"
            hover[n] = f"<b>{n}</b> · {state}{extra}"
        edge_styles = []
        for u, v in edges:
            if frozenset((u, v)) in tree_set:
                edge_styles.append({"color": EDGE_TREE, "width": 3.4})
            else:
                edge_styles.append({"color": EDGE_LIGHT, "width": 1.6})
        fig = _graph_figure(pos, nodes, edges, fill, textc, edge_styles, hover=hover, directed=False, height=390)
        ui.plot(fig, key="plot_bfs")
        ui.legend_row([("Actual", NODE_CURRENT), ("En la cola / pila", NODE_FRONTIER), ("Visitado", NODE_SOFT),
                       ("Arista del árbol", EDGE_TREE), ("Sin visitar", NODE_DEFAULT)])
        ui.callout("tip", ui.esc(step["msg"]), title=f"{algo} desde {start}:")
        if algo == "BFS":
            st.markdown(_chips_box("Cola", step["queue"], "amber"), unsafe_allow_html=True)
        else:
            st.markdown(_chips_box("Pila de recursión", step.get("stack", []), "amber"), unsafe_allow_html=True)
        st.markdown(_chips_box("Orden de visita", step["order"], ""), unsafe_allow_html=True)
        if algo == "BFS" and step["current"] is not None:
            dist_txt = ", ".join(f"{n}: {step['dist'][n]}" for n in sorted(step["dist"], key=lambda x: (step["dist"][x], x)))
            st.markdown(
                _chips_box("Distancias (aristas)", [f"{k} = {v}" for k, v in sorted(step["dist"].items(), key=lambda kv: (kv[1], kv[0]))], "light"),
                unsafe_allow_html=True,
            )
        elif algo == "BFS" and step["current"] is None:
            st.markdown(_chips_box("Distancias (aristas)", [f"{k} = {v}" for k, v in sorted(step["dist"].items(), key=lambda kv: (kv[1], kv[0]))], "light"), unsafe_allow_html=True)
        ui.stat_row(
            [
                {"k": "Paso", "v": f"{idx + 1} / {len(steps)}", "small": True, "accent": "blue"},
                {"k": "Visitados", "v": str(len(step["visited"])), "small": True, "accent": "green"},
                {"k": "Aristas del árbol", "v": str(len(step["tree_edges"])), "small": True, "accent": "amber"},
                {"k": "En cola / pila", "v": str(len(step["queue"]) if algo == "BFS" else len(step.get("stack", []))), "small": True, "accent": "coral"},
            ]
        )
        ui.callout(
            "insight",
            "<strong>BFS</strong> explora por niveles y da caminos mínimos contando aristas en grafos no ponderados. "
            "<strong>DFS</strong> se hunde todo lo que puede antes de retroceder: es la base de componentes conexas, detección de ciclos y orden topológico. "
            "Ambos cuestan O(V + E).",
            title="BFS vs DFS:",
        )
    if not res["order"] and not steps:
        return


# ---------------------------------------------------------------------------
# Tab 2: Dijkstra vs Bellman-Ford
# ---------------------------------------------------------------------------

def _tab_shortest() -> None:
    preset_key = st.session_state.get("sp_preset", "ciudad")
    preset = graphs.DIJKSTRA_PRESETS[preset_key]
    left, right = st.columns([0.88, 2.02], gap="large")
    with left:
        preset_key = st.selectbox("Grafo dirigido de ejemplo", options=list(graphs.DIJKSTRA_PRESETS),
                                  format_func=lambda k: graphs.DIJKSTRA_PRESETS[k]["label"], key="sp_preset")
        preset = graphs.DIJKSTRA_PRESETS[preset_key]
        df = pd.DataFrame(preset["edges"], columns=["u", "v", "w"])
        edited = st.data_editor(
            df, key=f"ed_sp_{preset_key}", num_rows="dynamic", hide_index=True, height=240, width="stretch",
            column_config={
                "u": st.column_config.TextColumn("u", width="small", required=False),
                "v": st.column_config.TextColumn("v", width="small", required=False),
                "w": st.column_config.NumberColumn("peso", width="small", step=1, required=False),
            },
        )
        edges, nodes, warnings = _parse_edges(edited, weighted=True)
    if warnings:
        ui.callout("warn", " ".join(warnings[:3]))
    if not nodes:
        with right:
            ui.callout("warn", "Agregá al menos una arista con peso para calcular caminos mínimos.")
        return
    if len(nodes) > 10:
        ui.callout("warn", "Hay más de 10 nodos: el dibujo puede quedar apretado.")
    with left:
        if st.session_state.get("sp_preset_prev") != preset_key:
            st.session_state["sp_preset_prev"] = preset_key
            st.session_state.pop("sp_start", None)
            st.session_state.pop("sp_target", None)
        if "sp_start" in st.session_state and st.session_state["sp_start"] not in nodes:
            del st.session_state["sp_start"]
        default_start = preset.get("start") if preset.get("start") in nodes else nodes[0]
        start = st.selectbox("Nodo de inicio", options=nodes, index=nodes.index(default_start), key="sp_start")
        if "sp_target" in st.session_state and st.session_state["sp_target"] not in nodes:
            del st.session_state["sp_target"]
        default_target = next((n for n in reversed(preset["nodes"]) if n != default_start), nodes[-1])
        target = st.selectbox("Destino (para resaltar el camino)", options=nodes, index=nodes.index(default_target), key="sp_target")
        algo = st.radio("Algoritmo a paso a paso", ["Dijkstra", "Bellman-Ford"], horizontal=True, key="sp_algo")
    pos = graphs.spring_layout(nodes, edges, directed=True, seed=7)
    dij = graphs.dijkstra(nodes, edges, start)
    bf = graphs.bellman_ford(nodes, edges, start)
    selected = dij if algo == "Dijkstra" else bf
    steps = selected["steps"]
    sig = (preset_key, algo, start, target, tuple(edges))
    with right:
        idx = _step_controls("sp_step", len(steps), sig, "Paso del algoritmo")
        step = steps[idx]
        negative_cycle = bool(bf.get("negative_cycle"))
        path = None if negative_cycle else graphs.shortest_path(selected.get("prev", {}), start, target)
        path_edges = {(path[i], path[i + 1]) for i in range(len(path) - 1)} if path else set()
        relaxed = {tuple(e) for e in step.get("relaxed", [])}
        detect = step.get("detect_edge")
        labels = _nf(tuple(e[2] for e in edges))
        edge_styles = []
        for (u, v, w) in edges:
            if detect is not None and (detect[0], detect[1]) == (u, v):
                style = {"color": EDGE_BAD, "width": 3.4, "dash": "dash"}
            elif (u, v) in relaxed:
                style = {"color": EDGE_ACTIVE, "width": 3.0}
            elif (u, v) in path_edges and not negative_cycle:
                style = {"color": EDGE_TREE, "width": 3.4}
            elif math.isfinite(step["dist"].get(u, math.inf)) and abs(step["dist"][u] + w - step["dist"].get(v, math.inf)) < 1e-9 and not negative_cycle:
                style = {"color": "#8EC4B3", "width": 2.0}
            else:
                style = {"color": EDGE_LIGHT, "width": 1.6}
            edge_styles.append(style)
        fill, textc, hover = {}, {}, {}
        for n in nodes:
            d = step["dist"].get(n, math.inf)
            if step["current"] == n:
                fill[n], textc[n], state = NODE_CURRENT, NODE_CURRENT_TEXT, "procesando ahora"
            elif n in step.get("finalized", set()):
                fill[n], textc[n], state = NODE_SOFT, NODE_DEFAULT_TEXT, "finalizado"
            elif detect is not None and n in detect:
                fill[n], textc[n], state = NODE_CURRENT, NODE_CURRENT_TEXT, "en la arista que delata el ciclo"
            else:
                fill[n], textc[n], state = NODE_DEFAULT, NODE_DEFAULT_TEXT, "sin finalizar"
            hover[n] = f"<b>{n}</b> · dist = {_wfmt(d)} · {state}"
        fig = _graph_figure(pos, nodes, edges, fill, textc, edge_styles, edge_labels=labels, hover=hover, directed=True, height=385)
        ui.plot(fig, key="plot_shortest")
        ui.legend_row([("Actual", NODE_CURRENT), ("Camino al destino", EDGE_TREE), ("Relajada en este paso", EDGE_ACTIVE),
                       ("Ciclo negativo", EDGE_BAD), ("Otras aristas", EDGE_LIGHT)])
        ui.callout("danger" if negative_cycle else "tip", ui.esc(step["msg"]), title=f"{algo} · {start} → {target}:")
        changed = set(step.get("changed", []))
        chips = []
        for n in nodes:
            d = step["dist"].get(n, math.inf)
            cls = "amber" if n in changed else ("coral" if step["current"] == n else "light")
            chips.append(f'<span class="node-chip {cls}">{ui.esc(n)}: {_wfmt(d)}</span>')
        st.markdown(f'<div class="queue-box"><span class="qname">Distancias actuales</span>{"".join(chips)}</div>', unsafe_allow_html=True)
        if negative_cycle:
            ui.callout(
                "danger",
                f"La arista <strong>{bf['detect_edge'][0]} → {bf['detect_edge'][1]}</strong> todavía se puede relajar después de V−1 pasadas. "
                "Hay un ciclo negativo alcanzable desde el inicio: las distancias no tienen mínimo bien definido (se puede dar vueltas y restar cada vez más).",
                title="Ciclo negativo detectado:",
            )
        elif "has_negative" in dij and dij["has_negative"]:
            ui.callout(
                "warn",
                "Este grafo tiene aristas negativas. Dijkstra las procesa igual, pero su invariante se rompe: cuando finaliza un nodo ya no vuelve a revisarlo. "
                "Mirá la tabla de abajo: Bellman-Ford da las distancias correctas y Dijkstra puede quedar corto.",
                title="Dijkstra no es correcto con pesos negativos:",
            )
        if path and not negative_cycle:
            cost = selected["dist"].get(target, math.inf)
            ui.callout(
                "ok",
                f"Camino mínimo de <strong>{start}</strong> a <strong>{target}</strong>: "
                f"<strong>{' → '.join(path)}</strong> con costo <strong>{_wfmt(cost)}</strong> (según {algo}).",
                title="Ruta óptima final (se resalta desde el inicio):",
            )
        elif not negative_cycle and target != start:
            ui.callout("warn", f"No hay camino de {start} a {target} en este grafo dirigido.")
        ui.stat_row(
            [
                {"k": "Paso", "v": f"{idx + 1} / {len(steps)}", "small": True, "accent": "blue"},
                {"k": "Nodos finalizados", "v": str(len(step.get("finalized", set()))), "small": True, "accent": "green"},
                {"k": "Relajaciones en el paso", "v": str(len(step.get("relaxed", []))), "small": True, "accent": "amber"},
                {"k": "Distancia a " + target, "v": _wfmt(step["dist"].get(target, math.inf)), "small": True, "accent": "coral"},
            ]
        )

    st.markdown('<div class="formula-label" style="margin-top:.4rem">Dijkstra vs Bellman-Ford: distancias finales</div>', unsafe_allow_html=True)
    rows = []
    any_diff = False
    for n in nodes:
        d = dij["dist"].get(n, math.inf)
        b = bf["dist"].get(n, math.inf)
        same = (math.isinf(d) and math.isinf(b)) or abs(d - b) < 1e-9
        if not same:
            any_diff = True
        b_text = _wfmt(b) if not bf["negative_cycle"] else "— (ciclo negativo)"
        same_text = '<span class="tag">coinciden</span>' if (same and not bf["negative_cycle"]) else ('<span class="tag coral">difieren</span>' if not bf["negative_cycle"] else '<span class="tag coral">no confiable</span>')
        rows.append([f"<strong>{n}</strong>", _wfmt(d), b_text, same_text])
    ui.show_table(["Nodo", "Dijkstra", "Bellman-Ford", "Comparación"], rows, numeric_cols=[1, 2])
    if bf["negative_cycle"]:
        ui.callout("danger", "Bellman-Ford detectó un ciclo negativo: ninguna de las dos columnas representa distancias mínimas válidas.", title="Resultado:")
    elif any_diff:
        ui.callout("warn", "Los resultados difieren: la causa es la arista (o aristas) negativa(s). Bellman-Ford es el correcto en este grafo; Dijkstra necesita pesos ≥ 0.", title="Resultado:")
    else:
        ui.callout("ok", "Ambos algoritmos coinciden en todas las distancias. Recordá las complejidades: Dijkstra con heap cuesta O((V+E) log V) y Bellman-Ford O(V·E).", title="Resultado:")


# ---------------------------------------------------------------------------
# Tab 3: Prim vs Kruskal
# ---------------------------------------------------------------------------

def _tab_mst() -> None:
    preset_key = st.session_state.get("mst_preset", "red")
    preset = graphs.MST_PRESETS[preset_key]
    left, right = st.columns([0.88, 2.02], gap="large")
    with left:
        preset_key = st.selectbox("Grafo no dirigido de ejemplo", options=list(graphs.MST_PRESETS),
                                  format_func=lambda k: graphs.MST_PRESETS[k]["label"], key="mst_preset")
        preset = graphs.MST_PRESETS[preset_key]
        df = pd.DataFrame(preset["edges"], columns=["u", "v", "w"])
        edited = st.data_editor(
            df, key=f"ed_mst_{preset_key}", num_rows="dynamic", hide_index=True, height=236, width="stretch",
            column_config={
                "u": st.column_config.TextColumn("u", width="small", required=False),
                "v": st.column_config.TextColumn("v", width="small", required=False),
                "w": st.column_config.NumberColumn("peso", width="small", step=1, required=False),
            },
        )
        edges, nodes, warnings = _parse_edges(edited, weighted=True)
    if warnings:
        ui.callout("warn", " ".join(warnings[:3]))
    if not nodes:
        with right:
            ui.callout("warn", "Agregá al menos una arista con peso para construir el árbol de expansión mínimo.")
        return
    if len(nodes) > 10:
        ui.callout("warn", "Hay más de 10 nodos: el dibujo puede quedar apretado.")
    with left:
        algo = st.radio("Algoritmo a paso a paso", ["Prim", "Kruskal"], horizontal=True, key="mst_algo")
        if "mst_start" in st.session_state and st.session_state["mst_start"] not in nodes:
            del st.session_state["mst_start"]
        default_start = preset.get("start") if preset.get("start") in nodes else nodes[0]
        start = st.selectbox("Inicio de Prim", options=nodes, index=nodes.index(default_start), key="mst_start",
                             disabled=algo != "Prim", help="Kruskal no necesita nodo inicial: ordena todas las aristas por peso.")
    pos = graphs.spring_layout(nodes, edges, directed=False, seed=16, method="spring")
    prim = graphs.prim_steps(nodes, edges, start)
    krus = graphs.kruskal_steps(nodes, edges)
    selected = prim if algo == "Prim" else krus
    steps = selected["steps"]
    sig = (preset_key, algo, start, tuple(edges))
    with right:
        idx = _step_controls("mst_step", len(steps), sig, "Paso del algoritmo")
        step = steps[idx]
        chosen = step.get("chosen")
        rejected_set = set(step.get("rejected", []))
        labels = _nf(tuple(e[2] for e in edges))
        fill, textc, hover = {}, {}, {}
        for n in nodes:
            if algo == "Prim":
                if step.get("current") == n:
                    fill[n], textc[n], state = NODE_CURRENT, NODE_CURRENT_TEXT, "recién agregado"
                elif n in step.get("added", set()):
                    fill[n], textc[n], state = NODE_SOFT, NODE_DEFAULT_TEXT, "en el árbol"
                else:
                    fill[n], textc[n], state = NODE_DEFAULT, NODE_DEFAULT_TEXT, "fuera del árbol"
            else:
                in_forest = any(n in (e[0], e[1]) for e in step.get("mst", []))
                if chosen is not None and n in (chosen[0], chosen[1]):
                    if step.get("accepted") is False:
                        fill[n], textc[n], state = NODE_FRONTIER, NODE_FRONTIER_TEXT, "arista rechazada"
                    else:
                        fill[n], textc[n], state = NODE_CURRENT, NODE_CURRENT_TEXT, "arista aceptada"
                elif in_forest:
                    fill[n], textc[n], state = NODE_SOFT, NODE_DEFAULT_TEXT, "en el bosque"
                else:
                    fill[n], textc[n], state = NODE_DEFAULT, NODE_DEFAULT_TEXT, "sin aristas aceptadas"
            hover[n] = f"<b>{n}</b> · {state}"
        edge_styles = []
        for edge in edges:
            u, v, w = edge
            if chosen is not None and (u, v, w) == chosen:
                if algo == "Kruskal" and step.get("accepted") is False:
                    edge_styles.append({"color": EDGE_BAD, "width": 3.2, "dash": "dash"})
                else:
                    edge_styles.append({"color": EDGE_ACTIVE, "width": 3.4})
            elif edge in step.get("mst", []):
                edge_styles.append({"color": EDGE_TREE, "width": 3.8})
            elif edge in rejected_set:
                edge_styles.append({"color": "#E4B9AE", "width": 1.8, "dash": "dash"})
            else:
                edge_styles.append({"color": EDGE_LIGHT, "width": 1.7})
        fig = _graph_figure(pos, nodes, edges, fill, textc, edge_styles, edge_labels=labels, hover=hover, directed=False, height=385)
        ui.plot(fig, key="plot_mst")
        ui.legend_row([("En el árbol / bosque", EDGE_TREE), ("Arista del paso", EDGE_ACTIVE), ("Rechazada por ciclo", EDGE_BAD),
                       ("Nodo actual", NODE_CURRENT), ("Otras aristas", EDGE_LIGHT)])
        kind = "warn" if (algo == "Kruskal" and step.get("accepted") is False) else "tip"
        if idx == len(steps) - 1 and chosen is None:
            kind = "ok"
        ui.callout(kind, ui.esc(step["msg"]), title=f"{algo} · costo acumulado {_wfmt(step.get('total', 0.0))}:")
        mst_edges = step.get("mst", [])
        if mst_edges:
            mst_txt = " · ".join(f"{u}–{v} ({_wfmt(w)})" for u, v, w in mst_edges)
            st.markdown(
                f'<div class="queue-box"><span class="qname">Aristas elegidas</span>'
                f'<span class="small-muted" style="font-family:var(--mono);font-size:.8rem">{ui.esc(mst_txt)}</span></div>',
                unsafe_allow_html=True,
            )
        ui.stat_row(
            [
                {"k": "Paso", "v": f"{idx + 1} / {len(steps)}", "small": True, "accent": "blue"},
                {"k": "Aristas en el árbol / bosque", "v": str(len(mst_edges)), "small": True, "accent": "green"},
                {"k": "Costo acumulado", "v": _wfmt(step.get("total", 0.0)), "small": True, "accent": "amber"},
                {"k": "Nodos en el árbol / tocados", "v": str(len(step.get("added", set())) if algo == "Prim" else len({x for e in mst_edges for x in e[:2]})), "small": True, "accent": "coral"},
            ]
        )
        if algo == "Prim" and len(step.get("added", set())) == 0:
            pass

    n = len(nodes)
    prim_edges = len(prim["mst"])
    krus_edges = len(krus["mst"])
    if prim_edges == n - 1 and krus_edges == n - 1 and abs(prim["total"] - krus["total"]) < 1e-9:
        ui.callout(
            "ok",
            f"El grafo es conexo. <strong>Prim</strong> ({n - 1} aristas) y <strong>Kruskal</strong> ({n - 1} aristas) coinciden en el costo mínimo: "
            f"<strong>{_wfmt(prim['total'])}</strong>. Puede haber varios AGM distintos con el mismo costo.",
            title="Comparación de algoritmos:",
        )
    elif abs(prim["total"] - krus["total"]) < 1e-9:
        ui.callout(
            "insight",
            f"El grafo es desconectado: ambos construyen un <strong>bosque abarcador mínimo</strong> de costo <strong>{_wfmt(prim['total'])}</strong> "
            f"({prim_edges} aristas). Prim reinicia en otra componente cuando no quedan aristas que crucen el corte; Kruskal simplemente procesa todas las aristas.",
            title="Comparación de algoritmos:",
        )
    else:
        ui.callout("warn", f"Prim da {_wfmt(prim['total'])} y Kruskal da {_wfmt(krus['total'])}. Revisá si editaste el grafo mientras se calculaba; ambos deberían coincidir en el costo.", title="Comparación:")
    ui.callout(
        "insight",
        "<strong>Prim</strong> hace crecer un árbol desde un nodo: en cada paso elige la arista más liviana que cruza el corte (árbol, resto). "
        "<strong>Kruskal</strong> ordena todas las aristas y agrega la más liviana que no forme ciclo, usando Union-Find. "
        "Ambos son voraces y correctos por las propiedades de corte y de ciclo. Con heap, Prim cuesta O(E log V); Kruskal, O(E log E).",
        title="Por qué funcionan:",
    )


# ---------------------------------------------------------------------------
# Tab 4: Topological sort
# ---------------------------------------------------------------------------

def _tab_topo() -> None:
    preset_key = st.session_state.get("topo_preset", "dag")
    preset = graphs.TOPO_PRESETS[preset_key]
    left, right = st.columns([0.86, 2.04], gap="large")
    with left:
        preset_key = st.selectbox("Grafo dirigido de ejemplo", options=list(graphs.TOPO_PRESETS),
                                  format_func=lambda k: graphs.TOPO_PRESETS[k]["label"], key="topo_preset")
        preset = graphs.TOPO_PRESETS[preset_key]
        df = pd.DataFrame(preset["edges"], columns=["u", "v"])
        edited = st.data_editor(
            df, key=f"ed_topo_{preset_key}", num_rows="dynamic", hide_index=True, height=236, width="stretch",
            column_config={
                "u": st.column_config.TextColumn("u (origen)", width="small", required=False),
                "v": st.column_config.TextColumn("v (destino)", width="small", required=False),
            },
        )
        edges, nodes, warnings = _parse_edges(edited, weighted=False)
        st.markdown(
            '<div class="small-muted">Una arista <strong>u → v</strong> significa que u debe venir antes que v '
            "(por ejemplo, un prerrequisito). Kahn procesa solo nodos con indegree 0.</div>",
            unsafe_allow_html=True,
        )
    if warnings:
        ui.callout("warn", " ".join(warnings[:3]))
    if not nodes:
        with right:
            ui.callout("warn", "Agregá al menos una arista dirigida (sin autolazos) para buscar un orden topológico.")
        return
    if len(nodes) > 10:
        ui.callout("warn", "Hay más de 10 nodos: el dibujo puede quedar apretado.")
    pos = graphs.dag_layout(nodes, edges)
    res = graphs.topo_steps(nodes, edges)
    steps = res["steps"]
    sig = (preset_key, tuple(edges))
    with right:
        idx = _step_controls("topo_step", len(steps), sig, "Paso del algoritmo de Kahn")
        step = steps[idx]
        processed_edges = {tuple(e) for e in step["processed_edges"]}
        order_set = set(step["order"])
        queue_set = set(step["queue"])
        blocked_set = set(step.get("blocked", []))
        fill, textc, hover = {}, {}, {}
        for n in nodes:
            indeg = step["indeg"].get(n, 0)
            if step["current"] == n:
                fill[n], textc[n], state = NODE_CURRENT, NODE_CURRENT_TEXT, "recién sacado de la cola"
            elif n in blocked_set:
                fill[n], textc[n], state = NODE_CURRENT, NODE_CURRENT_TEXT, "bloqueado por un ciclo"
            elif n in queue_set:
                fill[n], textc[n], state = NODE_FRONTIER, NODE_FRONTIER_TEXT, "en la cola (indegree 0)"
            elif n in order_set:
                fill[n], textc[n], state = NODE_SOFT, NODE_DEFAULT_TEXT, "ya procesado"
            else:
                fill[n], textc[n], state = NODE_DEFAULT, NODE_DEFAULT_TEXT, "esperando"
            hover[n] = f"<b>{n}</b> · indegree actual = {indeg} · {state}"
        edge_styles = []
        for u, v in edges:
            if (u, v) in processed_edges:
                edge_styles.append({"color": EDGE_TREE, "width": 3.2})
            else:
                edge_styles.append({"color": EDGE_LIGHT, "width": 1.7})
        fig = _graph_figure(pos, nodes, edges, fill, textc, edge_styles, hover=hover, directed=True, height=390)
        for n in nodes:
            fig.add_annotation(
                x=pos[n][0], y=pos[n][1] - 0.085, text=f"in {step['indeg'].get(n, 0)}", showarrow=False, xref="x", yref="y",
                font=dict(family=T.FONT_SANS, size=10.5, color="#667168"),
            )
        ui.plot(fig, key="plot_topo")
        ui.legend_row([("En la cola (indegree 0)", NODE_FRONTIER), ("Procesado", NODE_SOFT), ("Recién procesado", NODE_CURRENT),
                       ("Bloqueado por ciclo", NODE_CURRENT), ("Arista ya procesada", EDGE_TREE)])
        if res["has_cycle"] and idx == len(steps) - 1:
            kind, title = "danger", "¡No existe orden topológico!"
        elif res["has_cycle"] and step["current"] is None:
            kind, title = "warn", "Cola vacía antes de tiempo:"
        elif res["has_cycle"]:
            kind, title = "warn", "El grafo tiene un ciclo:"
        elif idx == len(steps) - 1:
            kind, title = "ok", "Orden topológico completo:"
        else:
            kind, title = "tip", f"Kahn · procesando {step['current'] or 'inicio'}:"
        ui.callout(kind, ui.esc(step["msg"]), title=title)
        st.markdown(_chips_box("Cola (indegree 0)", step["queue"], "amber"), unsafe_allow_html=True)
        st.markdown(_chips_box("Orden topológico parcial", step["order"], ""), unsafe_allow_html=True)
        if step.get("blocked"):
            st.markdown(_chips_box("Nodos atrapados", step["blocked"], "coral"), unsafe_allow_html=True)
        ui.stat_row(
            [
                {"k": "Paso", "v": f"{idx + 1} / {len(steps)}", "small": True, "accent": "blue"},
                {"k": "Procesados", "v": f"{len(step['order'])} / {len(nodes)}", "small": True, "accent": "green"},
                {"k": "En la cola", "v": str(len(step["queue"])), "small": True, "accent": "amber"},
                {"k": "¿Hay ciclo?", "v": "Sí" if step.get("blocked") else ("No (al final)" if (not res["has_cycle"] and idx == len(steps) - 1) else "Aún no se sabe"), "small": True, "accent": "coral"},
            ]
        )
        if res["has_cycle"]:
            ui.callout(
                "danger",
                f"Kahn procesó {len(res['order'])} de {len(nodes)} nodos y la cola quedó vacía. Los nodos restantes "
                f"({', '.join(res['blocked'])}) tienen indegree &gt; 0 y forman o dependen de un ciclo. Un grafo con ciclo no es un DAG y no admite orden topológico.",
                title="Diagnóstico:",
            )
        elif idx == len(steps) - 1:
            ui.callout("ok", f"El orden obtenido es <strong>{' → '.join(res['order'])}</strong>. Cualquier arista u → v respeta ese orden.", title="Resultado:")
        ui.callout(
            "insight",
            "Kahn mantiene una cola con los nodos que ya no tienen prerrequisitos pendientes (indegree 0). "
            "Saca uno, lo agrega al orden y descuenta 1 del indegree de sus vecinos. Si al final procesó todos los nodos, el orden es válido; si no, hay un ciclo. Cuesta O(V + E).",
            title="Cómo funciona Kahn:",
        )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "Un grafo G = (V, E) modela redes de todo tipo: rutas, dependencias, amistades, internet. "
        "Casi todos los algoritmos de grafos recorren aristas y vértices; la diferencia está en <strong>qué eligen primero</strong> "
        "y en qué garantizan. Y editando las aristas acá podés verlo pasar en vivo."
    )

    ui.section_head("Mapa conceptual", "Cinco preguntas, cinco algoritmos", tight=True)
    ui.mini_cards(
        [
            ("¿Qué nodos son alcanzables y a qué distancia?", "BFS y DFS", "BFS recorre por niveles con una cola y da caminos mínimos en aristas si el grafo no tiene pesos. DFS usa recursión/pila, se hunde y retrocede. Ambos O(V+E)."),
            ("¿Cuál es el camino más barato?", "Dijkstra y Bellman-Ford", "Dijkstra con cola de prioridad: O((V+E) log V), pero exige pesos ≥ 0. Bellman-Ford: O(V·E), acepta negativos y detecta ciclos negativos."),
            ("¿Cómo conectar todo pagando lo mínimo?", "Prim y Kruskal", "Ambos construyen un árbol de expansión mínimo (AGM). Prim hace crecer un árbol desde un nodo; Kruskal ordena aristas y usa Union-Find para evitar ciclos."),
            ("¿En qué orden hacer las tareas?", "Orden topológico (Kahn)", "Si las aristas son prerrequisitos, un orden topológico lista cada nodo antes que sus dependientes. Existe si y solo si el grafo dirigido no tiene ciclos (es un DAG)."),
        ],
        cols=4,
    )
    row = st.columns(2, gap="medium")
    with row[0]:
        ui.formula_card(
            "Recorridos y caminos",
            r"\begin{gathered}"
            r"\text{BFS/DFS} = O(V+E)\qquad \text{Dijkstra} = O((V+E)\log V) \\[3pt]"
            r"\text{Bellman-Ford} = O(V\cdot E)"
            r"\end{gathered}",
            "BFS usa cola (FIFO); DFS usa pila (LIFO) o recursión. La representación con listas de adyacencia ocupa O(V+E); la matriz de adyacencia, O(V²).",
        )
    with row[1]:
        ui.formula_card(
            "Árbol de expansión mínimo y DAG",
            r"\text{Prim} = O(E\log V)\quad \text{Kruskal} = O(E\log E)\qquad \text{Kahn} = O(V+E)",
            "Un AGM conecta todos los vértices con V−1 aristas y costo total mínimo. Kruskal lo logra con Union-Find; Prim, con una cola de prioridad.",
        )

    ui.section_head("Simulaciones", "Editá el grafo y seguí cada decisión", "Los grafos son tuyos: agregá, quitá o cambiá aristas y pesos en la tabla de la izquierda. Cada pestaña recalcula todo.")
    active = ui.sim_tabs(["BFS vs DFS", "Dijkstra vs Bellman-Ford", "Prim vs Kruskal", "Orden topológico"], "sim_grafos")
    if active == 0:
        _tab_traversal()
    elif active == 1:
        _tab_shortest()
    elif active == 2:
        _tab_mst()
    else:
        _tab_topo()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "grafos_1",
            "Un grafo dirigido tiene una arista negativa alcanzable desde el inicio, pero ningún ciclo negativo. ¿Qué algoritmo usarías para caminos mínimos desde ese inicio?",
            [
                "Dijkstra, porque siempre finaliza cada nodo una sola vez.",
                "Prim, porque también usa una cola de prioridad.",
                "Bellman-Ford, porque admite pesos negativos y detecta ciclos negativos.",
                "Kahn, porque procesa en orden topológico.",
            ],
            2,
            "Dijkstra supone pesos no negativos: al finalizar un nodo ya no lo revisa y puede quedar corto si aparece una arista negativa después. Bellman-Ford relaja todas las aristas V−1 veces y luego controla si hay ciclo negativo.",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
