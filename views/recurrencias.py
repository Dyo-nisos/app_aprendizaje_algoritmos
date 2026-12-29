"""Topic 02: recurrences and the Master Theorem."""

from __future__ import annotations

import math

import plotly.graph_objects as go
import streamlit as st

from algorithms import analysis
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "recurrencias"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

MASTER_PRESETS = [
    ("Merge sort", 2, 2, 1.0, 5),
    ("Búsqueda binaria", 1, 2, 0.0, 5),
    ("Strassen", 7, 2, 2.0, 4),
    ("Karatsuba", 3, 2, 1.0, 4),
]

SUB_PRESETS = {
    "merge": ("Merge sort", 2, 2, 1.0),
    "binary": ("Búsqueda binaria", 1, 2, 0.0),
    "tree": ("Recorrido de árbol", 2, 2, 0.0),
    "karatsuba": ("Karatsuba", 3, 2, 1.0),
    "strassen": ("Strassen", 7, 2, 2.0),
}


def _apply_master_preset(a: int, b: int, d: float, h: int) -> None:
    st.session_state["m_a"] = int(a)
    st.session_state["m_b"] = int(b)
    st.session_state["m_d"] = float(d)
    st.session_state["m_h"] = int(h)


def _tab_master() -> None:
    preset_cols = st.columns(4, gap="small")
    for col, (label, a, b, d, h) in zip(preset_cols, MASTER_PRESETS):
        with col:
            st.button(
                label, key=f"master_preset_{label}", on_click=_apply_master_preset,
                args=(a, b, d, h), width="stretch",
            )

    st.session_state.setdefault("m_a", 2)
    st.session_state.setdefault("m_b", 2)
    st.session_state.setdefault("m_d", 1.0)
    st.session_state.setdefault("m_h", 5)

    controls, right = st.columns([0.78, 2.1], gap="large")
    with controls:
        a = st.slider("a · subproblemas", min_value=1, max_value=8, step=1, key="m_a")
        b = st.slider("b · factor de división", min_value=2, max_value=6, step=1, key="m_b")
        d = st.slider("d · costo de combinar, f(n) = Θ(n^d)", min_value=0.0, max_value=4.0, step=0.25, key="m_d")
        h = st.slider("h · altura del árbol (n = b^h)", min_value=1, max_value=5, step=1, key="m_h")
        n = b**h
        st.markdown(
            f'<div class="mini-card"><div class="label">Recurrencia actual</div>'
            f'<div style="font-family:var(--mono);font-size:.88rem;line-height:1.7;color:#1B2721">'
            f'T(n) = {a}·T(n/{b}) + Θ(n<sup>{ui.sp(d, 2).rstrip("0").rstrip(",")}</sup>)<br>'
            f'n = {b}<sup>{h}</sup> = {ui.sp(n)}</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="small-muted" style="margin-top:.5rem">Los botones de arriba cargan recurrencias conocidas. '
            "Después movés los sliders y mirás qué caso del teorema aparece.</div>",
            unsafe_allow_html=True,
        )

    master = analysis.master_analysis(a, b, d, h)
    with right:
        case = master["case"]
        case_title = {1: "las hojas dominan", 2: "trabajo equilibrado en todos los niveles", 3: "la raíz domina"}[case]
        kind = {1: "ok", 2: "insight", 3: "warn"}[case]
        ui.callout(
            kind,
            f"<strong>Caso {case}: {case_title}.</strong> {master['balance']} "
            f"Entonces <strong>T(n) = {master['theta']}</strong>.",
            title=f"log_{b}({a}) = {master['alpha']:.3f} frente a d = {d:g}.",
        )
        viz = st.radio(
            "Visualización", ["Costo por nivel", "Árbol de recursión"], horizontal=True,
            key="master_viz", label_visibility="collapsed",
        )
        if viz == "Costo por nivel":
            levels = list(range(h + 1))
            labels = []
            for k in levels:
                if k == 0:
                    part = "raíz"
                elif k == h:
                    part = "hojas"
                else:
                    part = f"nivel {k}"
                labels.append(f"Nivel {k} · {part}")
            vals = master["levels"]
            colors = [T.SERIES[k % len(T.SERIES)] for k in levels]
            fig = go.Figure(
                go.Bar(
                    x=list(reversed(vals)), y=list(reversed(labels)), orientation="h",
                    marker=dict(color=list(reversed(colors)), line=dict(width=0)),
                    text=[ui.big(v) for v in reversed(vals)], textposition="outside",
                    cliponaxis=False,
                    hovertemplate="%{y}<br>trabajo total = %{x:,.2f}<extra></extra>",
                )
            )
            ui.base_layout(
                fig, height=420, x_title="trabajo total en el nivel", y_title="",
                showlegend=False, margin=dict(l=124, r=130, t=22, b=54),
            )
            fig.update_xaxes(showgrid=True, gridcolor=T.GRID)
            ui.plot(fig, key="plot_master_levels")
            ui.legend_row([(f"n^{master['alpha']:.2f} = {ui.big(master['leaves'])} hojas", T.SERIES[0]),
                           (f"n^d = {ui.big(master['nd'])} por nivel", T.AMBER)])
        else:
            tree = analysis.tree_layout(a, b, d, h)
            fig = go.Figure()
            ex, ey = [], []
            for p_id, c_id in tree["edges"]:
                p, c = tree["nodes"][p_id], tree["nodes"][c_id]
                ex.extend([p["x_plot"], c["x_plot"], None])
                ey.extend([h - p["level"], h - c["level"], None])
            fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color="#C9C0B0", width=1.3),
                                     hoverinfo="skip", showlegend=False))
            xs = [nd["x_plot"] for nd in tree["nodes"]]
            ys = [h - nd["level"] for nd in tree["nodes"]]
            intens = [nd["intensity"] for nd in tree["nodes"]]
            sizes = [10 + 20 * (nd["intensity"] ** 0.55) for nd in tree["nodes"]]
            hover = [
                f"Nivel {nd['level']}<br>{ui.sp(nd['level_nodes'])} nodo(s) en el nivel<br>"
                f"tamaño del subproblema = {ui.sp(nd['size'], 2).rstrip('0').rstrip(',') if nd['size'] % 1 else int(nd['size'])}<br>"
                f"trabajo por nodo = {ui.big(nd['wpn'])}<br>trabajo del nivel = {ui.big(tree['level_costs'][nd['level']])}"
                for nd in tree["nodes"]
            ]
            fig.add_trace(
                go.Scatter(
                    x=xs, y=ys, mode="markers", marker=dict(
                        size=sizes, color=intens, cmin=0, cmax=1,
                        colorscale=[[0, "#DCEFE8"], [1, "#0E6B5C"]],
                        line=dict(color="#FFFDF8", width=1.4),
                    ),
                    text=hover, hovertemplate="%{text}<extra></extra>", showlegend=False,
                    cliponaxis=False,
                )
            )
            fig.update_layout(
                height=420, margin=dict(l=78, r=26, t=24, b=28),
                xaxis=dict(range=[-0.03, 1.03], visible=False, fixedrange=True),
                yaxis=dict(
                    range=[-0.6, h + 0.65], tickmode="array",
                    tickvals=list(range(h + 1)),
                    ticktext=[f"Nivel {h - v}" for v in range(h + 1)],
                    showgrid=False, zeroline=False, title="",
                ),
            )
            ui.base_layout(fig, height=420, showlegend=False, margin=dict(l=78, r=26, t=24, b=28))
            fig.update_xaxes(range=[-0.03, 1.03], visible=False, fixedrange=True)
            fig.update_yaxes(
                range=[-0.6, h + 0.65], tickmode="array", tickvals=list(range(h + 1)),
                ticktext=[f"Nivel {h - v}" for v in range(h + 1)], showgrid=False, title="",
            )
            ui.plot(fig, key="plot_master_tree")
            if not tree["full"]:
                ui.callout(
                    "tip",
                    f"El árbol completo tendría {ui.sp(tree['total'])} nodos. Para que siga siendo legible se muestran hasta "
                    "12 nodos por nivel: el tamaño y el color de cada punto resumen el trabajo de todos los nodos de ese nivel.",
                    title="Vista esquemática:",
                )
            else:
                ui.callout(
                    "tip",
                    "Cada punto es un subproblema. El color y el tamaño indican cuánto trabajo aporta su nivel al costo total.",
                    title="Lectura del árbol:",
                )

    ui.stat_row(
        [
            {"k": "a, b, d, h", "v": f"{a}, {b}, {d:g}, {h}", "small": True, "accent": "blue"},
            {"k": "log_b(a)", "v": f"{master['alpha']:.3f}", "small": True, "accent": "blue"},
            {"k": f"n^log_b(a) = {ui.sp(n)}^{master['alpha']:.2f}", "v": ui.big(master["leaves"]), "small": True, "accent": "green", "s": f"hojas · n = {ui.sp(n)}"},
            {"k": f"n^d = {ui.sp(n)}^{d:g}", "v": ui.big(master["nd"]), "small": True, "accent": "amber", "s": "trabajo de la raíz"},
            {"k": "T(n) exacta (T(1)=1)", "v": ui.big(master["exact"]), "small": True, "accent": "coral"},
            {"k": "Orden asintótico", "v": master["theta"], "small": True, "cls": "green", "accent": "green"},
        ]
    )
    st.latex(
        rf"T(n) = {a}\,T\!\left(\left\lfloor\frac{{n}}{{{b}}}\right\rfloor\right) + \Theta(n^{{{d:g}}})"
        rf"\qquad\Longrightarrow\qquad T(n) = {master['theta_latex']}"
    )


def _tab_substitution() -> None:
    controls, right = st.columns([0.8, 2.08], gap="large")
    with controls:
        preset_key = st.selectbox(
            "Recurrencia", options=list(SUB_PRESETS),
            format_func=lambda k: SUB_PRESETS[k][0], key="sub_preset",
        )
        label, a, b, d = SUB_PRESETS[preset_key]
        h = st.slider("Altura h (n = b^h)", min_value=2, max_value=5, value=4, step=1, key="sub_h")
        if st.session_state.get("sub_k", 2) > h:
            st.session_state["sub_k"] = h
        st.session_state.setdefault("sub_k", 2)
        k = st.slider("Sustituciones k", min_value=0, max_value=int(h), step=1, key="sub_k")
        st.markdown(
            f'<div class="mini-card"><div class="label">Qué hace una sustitución</div>'
            f'<p>Cada vez que reemplazás <strong>T(n)</strong> por <strong>{a}·T(n/{b}) + Θ(n<sup>{d:g}</sup>)</strong> '
            f"bajás un nivel del árbol y sumás el costo de ese nivel. Después de k pasos quedan {a}·k subproblemas pendientes.</p></div>",
            unsafe_allow_html=True,
        )
    with right:
        state = analysis.substitution_state(a, b, d, int(h), int(k))
        master = analysis.master_analysis(a, b, d, int(h))
        st.markdown('<div class="formula-label">Expansión paso a paso</div>', unsafe_allow_html=True)
        st.latex(state["latex"])
        exact_total = master["exact"]
        pending_remaining = exact_total - state["accumulated"]
        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=["T(n)"], x=[state["accumulated"]], orientation="h", name="Ya desplegado",
            marker=dict(color=T.GREEN), text=[ui.big(state["accumulated"])], textposition="inside",
            hovertemplate="Trabajo ya desplegado: %{x:,.2f}<extra></extra>",
        ))
        fig.add_trace(go.Bar(
            y=["T(n)"], x=[pending_remaining], orientation="h", name=f"Pendiente dentro de {state['pending']}·T({state['remaining_size']:g})",
            marker=dict(color=T.AMBER_SOFT, line=dict(color=T.AMBER, width=1.5)),
            text=[ui.big(pending_remaining)], textposition="inside", textfont=dict(color="#6B4308"),
            hovertemplate="Trabajo que queda por resolver: %{x:,.2f}<extra></extra>",
        ))
        ui.base_layout(fig, height=220, x_title="costo total T(n) = " + ui.big(exact_total), showlegend=True,
                       margin=dict(l=54, r=22, t=46, b=54))
        fig.update_layout(barmode="stack")
        fig.update_yaxes(showgrid=False, showticklabels=False)
        fig.update_xaxes(showgrid=True, gridcolor=T.GRID)
        ui.plot(fig, key="plot_substitution")
        if k == int(h):
            ui.callout(
                "ok",
                f"Llegaste a los casos base: T({ui.sp(state['n'])}) = {ui.big(exact_total)}. "
                f"El árbol completo tiene {h} niveles y coincide con T(n) = {master['theta']}.",
                title="Expansión completa:",
            )
        else:
            ui.callout(
                "tip",
                f"Quedan <strong>{ui.sp(state['pending'])}</strong> subproblemas de tamaño <strong>{ui.sp(state['remaining_size'])}</strong> "
                f"sin resolver, y ya llevás acumulado <strong>{ui.big(state['accumulated'])}</strong>. "
                "Seguí aumentando k para ver cómo se reparte el costo entre niveles.",
            )
    ui.stat_row(
        [
            {"k": "Sustituciones k", "v": f"{k} / {h}", "small": True, "accent": "blue"},
            {"k": "Trabajo ya desplegado", "v": ui.big(state["accumulated"]), "small": True, "accent": "green"},
            {"k": "Subproblemas pendientes", "v": ui.big(state["pending"]), "small": True, "accent": "amber"},
            {"k": "Tamaño pendiente", "v": ui.sp(state["remaining_size"]), "small": True, "accent": "amber"},
            {"k": "Total T(n) exacto", "v": ui.big(exact_total), "small": True, "accent": "coral"},
            {"k": "Orden", "v": master["theta"], "small": True, "cls": "green", "accent": "green"},
        ]
    )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "Una recurrencia describe el costo de un algoritmo que se llama a sí mismo. "
        "El <strong>Teorema Maestro</strong> no es magia: compara el trabajo de las hojas (n<sup>log_b a</sup>) con el trabajo de la raíz (n<sup>d</sup>). "
        "Si las hojas ganan, mandan las hojas; si gana la raíz, manda la raíz; si empatan, aparece un factor log n."
    )

    ui.section_head("Mapa conceptual", "Tres formas de resolver la misma recurrencia", tight=True)
    ui.mini_cards(
        [
            ("Método de sustitución", "Adivinar y demostrar", "Proponés una cota (por ejemplo T(n) = O(n log n)) y la demostrás por inducción. Sirve para verificar, no tanto para descubrir."),
            ("Árbol de recursión", "Ver dónde se paga", "Dibujás los subproblemas por nivel, sumás el costo de cada nivel y sumás todos los niveles. Es la fuente de la intuición del Teorema Maestro."),
            ("Teorema Maestro", "Atajo para recurrencias balanceadas", "Para T(n) = aT(n/b) + Θ(n^d), alcanza comparar d con log_b(a). No cubre todos los casos (por ejemplo f(n) = n log n), pero resuelve los más frecuentes."),
        ],
        cols=3,
    )
    ui.formula_card(
        "Teorema Maestro (versión con f(n) = Θ(n^d))",
        r"T(n) = a\,T\!\left(\frac{n}{b}\right) + \Theta(n^d),\quad a\ge 1,\ b>1"
        r"\qquad\Longrightarrow\qquad "
        r"T(n) = \begin{cases}"
        r"\Theta\!\left(n^{\log_b a}\right) & d < \log_b a \quad\text{(hojas)} \\[4pt]"
        r"\Theta\!\left(n^d \log n\right) & d = \log_b a \quad\text{(equilibrio)} \\[4pt]"
        r"\Theta\!\left(n^d\right) & d > \log_b a \quad\text{(raíz)}"
        r"\end{cases}",
        "Vale para n = b^h. Los pisos y techos en T(n) no cambian el resultado. En el caso 3 se pide una condición de regularidad que se cumple automáticamente cuando f(n) = Θ(n^d).",
    )
    ui.callout(
        "tip",
        "Pensá el árbol como una balanza: en el nivel k hay <strong>a<sup>k</sup></strong> subproblemas de tamaño <strong>n/b<sup>k</sup></strong>, "
        "así que el trabajo del nivel es a<sup>k</sup>·(n/b<sup>k</sup>)<sup>d</sup> = n<sup>d</sup>·(a/b<sup>d</sup>)<sup>k</sup>. "
        "Si a/b<sup>d</sup> &gt; 1 el costo crece hacia las hojas; si es &lt; 1 decrece; si es = 1 todos los niveles cuestan lo mismo.",
        title="La idea en una línea",
    )

    ui.section_head("Simulaciones", "Armá el árbol y mirá quién paga", "Dos pestañas: el teorema completo y la expansión paso a paso.")
    active = ui.sim_tabs(["Teorema Maestro", "Sustitución paso a paso"], "sim_recurrencias")
    if active == 0:
        _tab_master()
    else:
        _tab_substitution()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "recurrencias_1",
            "¿Cuál es el orden de crecimiento de T(n) = 4T(n/2) + n?",
            [
                "Θ(n²), porque log₂ 4 = 2 > 1 y las hojas dominan.",
                "Θ(n log n), porque el árbol está balanceado.",
                "Θ(n log² n), porque hay log n niveles y cada uno cuesta n log n.",
                "Θ(n² log n), porque hay que multiplicar por log n.",
            ],
            0,
            "a = 4, b = 2, d = 1. Entonces log₂ 4 = 2 > 1: caso 1 del Teorema Maestro, T(n) = Θ(n²).",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
