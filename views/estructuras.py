"""Topic 04: hashing, B-trees and external sorting."""

from __future__ import annotations

import math

import plotly.graph_objects as go
import streamlit as st

from algorithms import structures
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "estructuras"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

M_OPTIONS = [7, 11, 13, 17, 19, 23]
N_OPTIONS = [1_000, 5_000, 10_000, 50_000, 100_000, 500_000, 1_000_000]


def _hash_visual(res: dict) -> str:
    if res["strategy"] == "chaining":
        rows = []
        for idx, chain in enumerate(res["buckets"]):
            if chain:
                parts = []
                for pos, key in enumerate(chain):
                    cls = "collided" if pos > 0 else ""
                    parts.append(f'<span class="hash-key {cls}">{key}</span>')
                content = '<span class="hash-arrow">→</span>'.join(parts)
            else:
                content = '<span class="hash-empty">vacía</span>'
            rows.append(f'<div class="hash-row"><div class="hash-index">{idx}</div><div class="hash-chain">{content}</div></div>')
        return '<div class="hash-scroll"><div class="hash-table">' + "".join(rows) + "</div></div>"
    slot_probes = {info["slot"]: info["probes"] for info in res["key_info"]}
    cells = []
    for idx, key in enumerate(res["table"]):
        if key is None:
            cls, ok, op = "empty", "·", "libre"
        else:
            probes = slot_probes.get(idx, 1)
            cls = "filled probed" if probes > 1 else "filled"
            ok = str(key)
            op = f"{probes} sonda" + ("s" if probes != 1 else "")
        cells.append(f'<div class="open-cell {cls}"><div class="oi">{idx}</div><div class="ok">{ok}</div><div class="op">{op}</div></div>')
    return '<div class="open-grid">' + "".join(cells) + "</div>"


def _btree_figure(root: structures.BNode, m: int, last_key: int | None) -> go.Figure:
    layout = structures.btree_layout(root, m)
    height = layout["height"]
    xs = [n["x"] for n in layout["nodes"]]
    ys = [-n["depth"] for n in layout["nodes"]]
    fig = go.Figure()
    ex, ey = [], []
    for edge in layout["edges"]:
        ex.extend([edge["x0"], edge["x1"], None])
        ey.extend([-edge["y0"], -edge["y1"], None])
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color="#A9B8AF", width=1.8), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers", marker=dict(size=1, opacity=0), hoverinfo="skip", showlegend=False))
    shapes, annotations = [], []
    for nd in layout["nodes"]:
        keys = nd["keys"]
        k = len(keys)
        slot_w, gap, pad = 0.54, 0.07, 0.10
        inner_w = k * slot_w + (k - 1) * gap
        total_w = inner_w + 2 * pad
        x, y = nd["x"], -nd["depth"]
        shapes.append(dict(
            type="rect", x0=x - total_w / 2, x1=x + total_w / 2, y0=y - 0.29, y1=y + 0.29,
            line=dict(color=T.GREEN, width=2.2), fillcolor="#E1EFE9", layer="above",
        ))
        start = x - inner_w / 2
        for j, key in enumerate(keys):
            x0 = start + j * (slot_w + gap)
            x1 = x0 + slot_w
            is_last = last_key is not None and key == last_key
            shapes.append(dict(
                type="rect", x0=x0, x1=x1, y0=y - 0.18, y1=y + 0.18,
                line=dict(color="#F0A22E" if is_last else "#B7D3C8", width=1.4),
                fillcolor=T.AMBER if is_last else "#FFFDF8", layer="above",
            ))
            annotations.append(dict(
                x=(x0 + x1) / 2, y=y, text=str(key), showarrow=False,
                font=dict(family=T.FONT_MONO, size=13.5, color=T.INK), xref="x", yref="y",
            ))
    fig.update_layout(shapes=shapes, annotations=annotations)
    min_x, max_x = (min(xs), max(xs)) if xs else (0, 0)
    fig_height = max(250, 150 + height * 112)
    ui.base_layout(fig, height=fig_height, showlegend=False, margin=dict(l=20, r=20, t=20, b=16))
    fig.update_xaxes(visible=False, range=[min_x - 2.5, max_x + 2.5], fixedrange=True, showgrid=False)
    fig.update_yaxes(visible=False, range=[-(height - 1) - 0.64, 0.64], fixedrange=True, showgrid=False)
    return fig


def _tab_hash() -> None:
    controls, right = st.columns([0.82, 2.08], gap="large")
    with controls:
        m = st.selectbox("Tamaño de la tabla m (primo)", options=M_OPTIONS, index=1, key="hash_m")
        hash_fn = st.selectbox(
            "Función hash", options=list(structures.HASH_FUNCTIONS),
            format_func=lambda k: structures.HASH_LABELS[k], key="hash_fn",
        )
        strategy = st.selectbox(
            "Manejo de colisiones", options=list(structures.STRATEGIES),
            format_func=lambda k: structures.STRATEGY_LABELS[k], key="hash_strategy",
        )
        raw = st.text_input("Claves (enteros separados por coma)", value="23, 45, 12, 34, 56, 78, 91, 18", key="hash_keys", max_chars=160)
        st.markdown(
            '<div class="small-muted">Editá las claves o cambiá m. Probá <strong>m = 7</strong> con estas mismas claves '
            "para ver cómo sube el factor de carga y aparecen más colisiones.</div>",
            unsafe_allow_html=True,
        )
        keys, error = ui.parse_int_list(raw, minimum=0, maximum=9999, limit=40)
    if error:
        ui.callout("warn", error)
        return
    res = structures.simulate_hash(keys, int(m), hash_fn, strategy)
    with controls:
        st.markdown(
            f'<div class="mini-card" style="margin-top:.4rem"><div class="label">Fórmula activa</div>'
            f'<div style="font-family:var(--mono);font-size:.8rem;line-height:1.55;color:#1B2721">'
            f'{ui.esc(structures.HASH_LABELS[hash_fn].split(": ", 1)[1])}<br>'
            f'<span style="color:#647168">Estrategia: {ui.esc(structures.STRATEGY_LABELS[strategy])}</span></div></div>',
            unsafe_allow_html=True,
        )
    alpha = res["load"]
    if strategy == "linear" and alpha < 1:
        theory = 0.5 * (1 + 1 / (1 - alpha))
        theory_text = f"≈ {ui.sp(theory, 2)} sondas exitosas en teoría"
    else:
        theory = None
        theory_text = ""

    with right:
        st.markdown(
            f'<div class="formula-label">Tabla hash · m = {m} · α = {ui.sp(alpha, 2)}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(_hash_visual(res), unsafe_allow_html=True)
        if res["duplicates"]:
            ui.callout("tip", f"Se ignoraron claves repetidas: {', '.join(str(k) for k in res['duplicates'])}.")
        if strategy != "chaining":
            if res["rejected"]:
                ui.callout(
                    "warn",
                    f"No hubo lugar para: {', '.join(str(k) for k in res['rejected'])}. "
                    "El sondeo recorrió todos los casilleros sin encontrar uno libre.",
                    title="Tabla llena:",
                )
        if res["inserted"]:
            infos = res["key_info"]
            fig = go.Figure(
                go.Bar(
                    x=[str(i["key"]) for i in infos], y=[i["probes"] for i in infos],
                    marker=dict(color=[T.AMBER if i["probes"] > 1 else T.GREEN for i in infos], line=dict(width=0)),
                    text=[str(i["probes"]) for i in infos], textposition="outside", cliponaxis=False,
                    hovertemplate="clave %{x}<br>sondas en búsqueda exitosa = %{y}<extra></extra>",
                )
            )
            ui.base_layout(fig, height=250, x_title="clave", y_title="sondas", showlegend=False)
            fig.update_xaxes(type="category")
            fig.update_yaxes(dtick=1 if res["max_probe"] <= 8 else None, rangemode="tozero")
            ui.plot(fig, key="plot_hash_probes")
            ui.legend_row([("Búsqueda en 1 sonda", T.GREEN), ("Necesita más de 1 sonda", T.AMBER)])
        else:
            ui.callout("warn", "Ingresá al menos una clave para ver la tabla y el gráfico.")

    ui.stat_row(
        [
            {"k": "Claves insertadas", "v": str(res["inserted"]), "small": True, "accent": "green"},
            {"k": "Factor de carga α = n/m", "v": ui.sp(alpha, 2), "small": True, "accent": "blue"},
            {"k": "Sondas promedio", "v": ui.sp(res["avg_probe"], 2), "small": True, "accent": "amber", "s": "búsqueda exitosa"},
            {"k": "Sonda máxima", "v": str(res["max_probe"]), "small": True, "accent": "coral"},
            {"k": "Claves con colisión", "v": str(res["collisions"]), "small": True, "accent": "coral"},
        ]
    )
    if strategy == "chaining":
        insight = (
            f"Con α = {ui.sp(alpha, 2)}, una búsqueda exitosa promedia {ui.sp(res['avg_probe'], 2)} sondas. "
            f"La cota esperada es Θ(1 + α) ≈ {ui.sp(1 + alpha, 2)}: el encadenamiento tolera bien α &gt; 1, pero cada sonda extra es un salto en memoria."
        )
    elif strategy == "linear":
        insight = (
            f"El sondeo lineal forma <strong>clusters</strong>: claves con h(k) distinto compiten por los mismos casilleros ocupados. "
            f"Con α = {ui.sp(alpha, 2)}, el costo exitoso esperado ronda ½(1 + 1/(1−α)) {theory_text}. "
            "Cuando α se acerca a 1, el rendimiento se derrumba."
        )
    else:
        insight = (
            f"El sondeo cuadrático evita los clusters primarios del sondeo lineal, pero las claves que comparten h(k) "
            f"recorren la misma secuencia de saltos (clusters secundarios). Con α = {ui.sp(alpha, 2)} se necesitan unas "
            f"{ui.sp(res['avg_probe'], 2)} sondas promedio y {res['max_probe']} en el peor caso de esta tabla."
        )
    ui.callout("insight", insight, title="Lectura de los números:")
    with st.expander("Ver h(k), posición y sondas por clave"):
        rows = []
        for info in res["key_info"]:
            if strategy == "chaining":
                pos = f"cadena {info['home']}, lugar {info['probes']}"
            else:
                pos = f"casillero {info['slot']} (home {info['home']})"
            rows.append([f"<strong>{info['key']}</strong>", str(info["home"]), pos, str(info["probes"])])
        ui.show_table(["Clave", "h(k) = cubeta base", "Posición final", "Sondas (búsqueda exitosa)"], rows, numeric_cols=[1, 3])


def _tab_btree() -> None:
    controls, right = st.columns([0.8, 2.1], gap="large")
    with controls:
        m = st.selectbox("Orden m (máximo de hijos)", options=[3, 4, 5, 6], index=1, key="bt_m")
        raw = st.text_input("Claves a insertar (en orden)", value="10, 20, 30, 40, 50, 60, 70, 80, 90, 25, 35, 45", key="bt_keys", max_chars=160)
        keys, error = ui.parse_int_list(raw, minimum=0, maximum=9999, limit=16)
    if error:
        ui.callout("warn", error)
        return
    max_keys = m - 1
    min_keys = math.ceil(m / 2) - 1
    with controls:
        st.session_state.setdefault("bt_step", len(keys))
        if st.session_state["bt_step"] > len(keys):
            st.session_state["bt_step"] = len(keys)
        step = st.slider("Insertar hasta la clave i", min_value=0, max_value=len(keys), step=1, key="bt_step")
        st.markdown(
            f'<div class="mini-card"><div class="label">Reglas del B-árbol de orden {m}</div>'
            f'<p>Cada nodo guarda entre <strong>{min_keys}</strong> y <strong>{max_keys}</strong> claves (la raíz puede tener menos) '
            f'y tiene hasta <strong>{m}</strong> hijos. Todas las hojas quedan a la misma profundidad. '
            "Cuando un nodo se desborda, se parte y una clave sube al padre.</p></div>",
            unsafe_allow_html=True,
        )
    if not keys:
        with right:
            ui.callout("warn", "Ingresá al menos una clave para construir el árbol.")
        return
    history = structures.btree_history(keys, int(m))
    entry = history[int(step)]
    layout = {"height": 0, "n_nodes": 0, "n_keys": 0}
    with right:
        if entry["root"] is None:
            ui.callout("tip", "El árbol está vacío. Movés el slider para insertar la primera clave y ver cómo se parte la raíz.")
        else:
            ok, errors, stats = structures.validate_btree(entry["root"], int(m))
            layout = structures.btree_layout(entry["root"], int(m))
            fig = _btree_figure(entry["root"], int(m), entry["key"] if entry["inserted"] else None)
            ui.plot(fig, key="plot_btree")
            event_text = " ".join(entry["events"]) if entry["events"] else "Sin overflow: la clave entra en una hoja sin partir nodos."
            if not entry["inserted"]:
                kind = "warn"
                title = f"Clave {entry['key']} repetida:"
            elif any(ev.startswith("Overflow") for ev in entry["events"]):
                kind = "insight"
                title = f"Insertar {entry['key']} provocó una partición:"
            else:
                kind = "tip"
                title = f"Insertar {entry['key']}:"
            ui.callout(kind, ui.esc(event_text), title=title)
            if not ok:
                ui.callout("danger", "Se detectó una violación de propiedades: " + "; ".join(errors))
            ui.legend_row([(f"Clave recién insertada ({entry['key']})", T.AMBER), ("Claves del nodo", "#FFFDF8")])
            ui.callout(
                "insight",
                f"Altura = <strong>{stats['height']}</strong> niveles · {stats['nodes']} nodos · {stats['keys']} claves · "
                f"{entry['splits']} particiones acumuladas. La altura crece como O(log_m n): con m = {m}, cada nivel multiplica "
                f"por hasta {m} la cantidad de claves que entran, y por eso un B-árbol hace pocos accesos a disco.",
                title="Consecuencia:",
            )
    ui.stat_row(
        [
            {"k": "Paso", "v": f"{int(step)} / {len(keys)}", "small": True, "accent": "blue"},
            {"k": "Altura", "v": str(layout["height"]) if entry["root"] else "0", "small": True, "accent": "green"},
            {"k": "Nodos", "v": str(layout["n_nodes"]) if entry["root"] else "0", "small": True, "accent": "amber"},
            {"k": "Claves en el árbol", "v": str(layout["n_keys"]) if entry["root"] else "0", "small": True, "accent": "violet"},
            {"k": "Particiones", "v": str(entry["splits"]), "small": True, "accent": "coral"},
        ]
    )


def _tab_external() -> None:
    c1, c2, c3 = st.columns([1.2, 1.4, 0.9], vertical_alignment="bottom", gap="large")
    with c1:
        n_records = st.selectbox("N · registros a ordenar", options=N_OPTIONS, index=4, format_func=lambda v: ui.sp(v), key="ext_n")
    with c2:
        m_buffer = st.slider("M · registros que entran en memoria (buffer)", min_value=3, max_value=64, value=8, step=1, key="ext_m")
    with c3:
        plan = structures.external_sort_plan(int(n_records), int(m_buffer))
        st.markdown(
            f'<div class="mini-card"><div class="label">Fan-in de mezcla</div>'
            f'<div style="font-family:var(--serif);font-size:1.55rem;font-weight:700;color:#1B2721">{plan["fan_in"]} runs</div>'
            f'<div class="small-muted">M − 1 buffers de entrada + 1 de salida</div></div>',
            unsafe_allow_html=True,
        )

    ui.stat_row(
        [
            {"k": "Runs iniciales", "v": ui.sp(plan["initial_runs"]), "small": True, "accent": "blue", "s": "⌈N / M⌉"},
            {"k": "Pasadas de mezcla", "v": str(plan["passes"]), "small": True, "accent": "amber", "s": "⌈log_(M−1) runs⌉"},
            {"k": "Registros transferidos", "v": ui.big(plan["total_io"]), "small": True, "accent": "coral", "s": f"{ui.sp(plan['total_io'] / 1e6, 2)} millones"},
            {"k": "Generación de runs", "v": ui.big(plan["generation_io"]), "small": True, "accent": "green", "s": "2N (leer + escribir)"},
            {"k": "Mezclas", "v": ui.big(plan["merge_io"]), "small": True, "accent": "violet", "s": f"2N × {plan['passes']} pasadas"},
        ]
    )

    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        passes = plan["runs_per_pass"]
        labels = ["Runs iniciales"] + [f"Pasada {i}" for i in range(1, len(passes))]
        fig = go.Figure(
            go.Scatter(
                x=labels, y=passes, mode="lines+markers+text",
                line=dict(color=T.GREEN, width=2.8),
                marker=dict(size=9, color=[T.GREEN if i == 0 else T.SERIES[1 + (i % 5)] for i in range(len(passes))],
                            line=dict(color="#FFFDF8", width=1.5)),
                text=[ui.big(v) for v in passes], textposition="top center", textfont=dict(size=11.5, color=T.INK),
                cliponaxis=False, hovertemplate="%{x}<br>%{y:,} runs<extra></extra>",
            )
        )
        ui.base_layout(fig, height=340, y_title="cantidad de runs (escala log)", showlegend=False, y_log=True)
        top = max(1.0, math.log10(max(passes)) * 1.22) if max(passes) > 0 else 1.0
        fig.update_yaxes(dtick=1, range=[0, top])
        ui.plot(fig, key="plot_ext_runs")
    with col_b:
        ms = [3, 4, 5, 6, 8, 10, 12, 16, 24, 32, 48, 64]
        ios = [structures.external_sort_plan(int(n_records), mm)["total_io"] / 1e6 for mm in ms]
        colors = [T.AMBER if mm == int(m_buffer) else "#B9D2C7" for mm in ms]
        fig = go.Figure(
            go.Bar(
                x=[str(mm) for mm in ms], y=ios, marker=dict(color=colors, line=dict(width=0)),
                text=[ui.sp(v, 1) if mm == int(m_buffer) else "" for v, mm in zip(ios, ms)],
                textposition="outside", cliponaxis=False,
                hovertemplate="M = %{x} registros<br>%{y:,.2f} millones de registros transferidos<extra></extra>",
            )
        )
        ui.base_layout(fig, height=340, x_title="M (registros en memoria)", y_title="millones de registros (E/S)", showlegend=False)
        fig.update_xaxes(type="category")
        ui.plot(fig, key="plot_ext_io")
        ui.legend_row([(f"Tu M = {m_buffer}", T.AMBER), ("Otros tamaños de buffer", "#B9D2C7")])

    st.markdown('<div class="formula-label">Modelo de costo usado</div>', unsafe_allow_html=True)
    st.latex(
        r"\text{E/S}(N, M) \;=\; 2N\left(1+\left\lceil \log_{M-1}\left\lceil \frac{N}{M}\right\rceil \right\rceil\right)"
        r"\qquad\Longrightarrow\qquad " + rf"{ui.big(plan['total_io'])}"
    )
    doubled = structures.external_sort_plan(int(n_records), min(64, int(m_buffer) * 2))
    ui.callout(
        "insight",
        f"Con M = {m_buffer} hacen falta <strong>{plan['passes']} pasadas</strong> y se transfieren "
        f"<strong>{ui.sp(plan['total_io'] / 1e6, 2)} millones</strong> de registros. Si duplicás el buffer a M = {min(64, m_buffer * 2)}, "
        f"las pasadas bajan a <strong>{doubled['passes']}</strong> y la E/S a <strong>{ui.sp(doubled['total_io'] / 1e6, 2)} millones</strong> "
        "(siempre que N &gt; M). El fan-in crece lineal con M, pero las pasadas caen logarítmicamente.",
        title="Qué gana al agrandar el buffer:",
    )
    ui.callout(
        "tip",
        "Modelo didáctico: cada pasada lee y escribe N registros, y la generación de runs también cuesta 2N. "
        "No se descuenta la última escritura cuando el resultado se consume al vuelo ni se modelan búsquedas dentro del bloque. "
        "Sirve para comparar configuraciones, no para predecir milisegundos exactos.",
        title="Supuestos del cálculo:",
    )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "Cuando los datos no entran en memoria o la búsqueda debe ser casi instantánea, cambian las estructuras: "
        "<strong>tablas hash</strong> para acceso esperado O(1), <strong>B-árboles</strong> para pocos accesos a disco y "
        "<strong>ordenación externa</strong> para ordenar más datos de los que caben en RAM."
    )

    ui.section_head("Mapa conceptual", "Tres respuestas a «buscar y ordenar a escala»", tight=True)
    ui.mini_cards(
        [
            ("Hashing", "Acceso esperado O(1)", "Una función hash convierte la clave en un índice. Si dos claves caen en el mismo lugar hay una colisión: se resuelve con encadenamiento o sondeo. El factor de carga α = n/m decide cuánto cuesta."),
            ("B-árboles", "Pensados para disco", "Cada nodo guarda muchas claves y tiene muchos hijos, de modo que el árbol es bajito. Buscar, insertar y borrar cuestan O(log_m n) accesos a nodos, y las hojas quedan siempre al mismo nivel."),
            ("Ordenación externa", "Merge con buffers", "Se generan runs ordenados de tamaño M, se escriben a disco y se fusionan con fan-in M−1. La métrica que importa no son comparaciones sino pasadas y transferencias de E/S."),
        ],
        cols=3,
    )
    row = st.columns(2, gap="medium")
    with row[0]:
        ui.formula_card(
            "Hashing: carga y sondas esperadas",
            r"\alpha=\frac{n}{m}\qquad"
            r"\text{encadenamiento: } \Theta(1+\alpha)\qquad"
            r"\text{sondeo lineal: } \Theta\!\left(\frac{1}{1-\alpha}\right)",
            "La segunda cota es para búsquedas exitosas con α &lt; 1 y hashing uniforme. Cuanto más cerca de 1 esté α, peor se pone el sondeo lineal.",
        )
    with row[1]:
        ui.formula_card(
            "B-árbol de orden m",
            r"\frac{m}{2}-1 \;\le\; \#\text{claves} \;\le\; m-1 \quad (\text{nodos internos}),\qquad h = O(\log_m n)",
            "Para m = 4: entre 1 y 3 claves por nodo interno, hasta 4 hijos. La raíz puede tener menos claves y todas las hojas están al mismo nivel.",
        )
    ui.formula_card(
        "Ordenación externa por mezcla (modelo simplificado)",
        r"\text{runs}=\left\lceil\frac{N}{M}\right\rceil,\qquad "
        r"p=\left\lceil\log_{M-1}(\text{runs})\right\rceil,\qquad "
        r"\text{E/S}=2N\,(1+p)",
        "Cada run se ordena en memoria y se escribe a disco. Cada pasada de mezcla usa M−1 buffers de entrada y 1 de salida.",
    )

    ui.section_head("Simulaciones", "Tres laboratorios de estructuras", "Cambiá claves, orden del árbol o tamaño del buffer y mirá las consecuencias.")
    active = ui.sim_tabs(["Tabla hash en vivo", "B-árbol de orden m", "Ordenación externa"], "sim_estructuras")
    if active == 0:
        _tab_hash()
    elif active == 1:
        _tab_btree()
    else:
        _tab_external()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "estructuras_1",
            "En una tabla hash con encadenamiento y factor de carga α = 0,9, ¿qué costo esperado tiene una búsqueda exitosa?",
            [
                "Θ(1) exacto, porque el hash encuentra la cubeta en un solo paso.",
                "Θ(1 + α) ≈ 1,9 sondas: la cubeta y el largo esperado de su cadena.",
                "Θ(1/(1−α)), igual que en el sondeo lineal.",
                "Θ(log n), porque la cadena se recorre con búsqueda binaria.",
            ],
            1,
            "Con encadenamiento, una búsqueda exitosa cuesta Θ(1 + α): llegar a la cubeta y recorrer la cadena. Con α = 0,9 son unas 1,9 sondas esperadas. La cota 1/(1−α) es del sondeo lineal, que forma clusters.",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
