"""Topic 01: asymptotic notation."""

from __future__ import annotations

import math

import plotly.graph_objects as go
import streamlit as st

from algorithms import analysis
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "asintotica"
TOPIC = TOPIC_BY_ID[TOPIC_ID]


def _swap_limit() -> None:
    f = st.session_state.get("lim_f", "twon2")
    g = st.session_state.get("lim_g", "n2")
    st.session_state["lim_f"] = g
    st.session_state["lim_g"] = f


def _fmt_ratio(value: float) -> str:
    if value == 0:
        return "0"
    if math.isinf(value):
        return "∞"
    if abs(value) >= 10_000 or abs(value) < 0.001:
        return ui.sci(value, 2)
    if abs(value) >= 100:
        return ui.sp(value, 1)
    return ui.sp(value, 3).rstrip("0").rstrip(",")


def _tab_race() -> None:
    controls, chart_col = st.columns([0.82, 2.05], gap="large")
    with controls:
        selected = st.multiselect(
            "Funciones a comparar",
            options=[f["key"] for f in analysis.RACE_FUNCTIONS],
            default=["n", "nlog", "n2", "2n"],
            format_func=lambda k: next(f["label"] for f in analysis.RACE_FUNCTIONS if f["key"] == k),
            key="race_funcs",
            max_selections=6,
        )
        n_max = st.slider("Tamaño máximo n", min_value=12, max_value=160, value=48, step=4, key="race_nmax")
        log_y = st.toggle("Escala logarítmica en Y", value=True, key="race_logy",
                          help="En escala logarítmica, la distancia vertical entre curvas mide su tasa de crecimiento.")
        look_n = st.slider("Mirar el valor en n =", min_value=2, max_value=int(n_max), value=min(32, int(n_max)), key="race_look")
        st.markdown(
            '<div class="small-muted">Probá con <strong>n = 160</strong> y activá <strong>n!</strong>: '
            "la diferencia entre polinomio y exponencial se vuelve evidente.</div>",
            unsafe_allow_html=True,
        )
    with chart_col:
        if not selected:
            ui.callout("warn", "Elegí al menos una función para ver la carrera.")
            return
        meta = {f["key"]: f for f in analysis.RACE_FUNCTIONS}
        fig = go.Figure()
        for key in selected:
            xs, ys = analysis.race_series(key, int(n_max))
            if log_y:
                xs, ys = zip(*[(x, y) for x, y in zip(xs, ys) if x >= 2])
                xs, ys = list(xs), list(ys)
            fig.add_trace(
                go.Scatter(
                    x=xs, y=ys, mode="lines", name=meta[key]["label"],
                    line=dict(color=meta[key]["color"], width=3),
                    hovertemplate="n = %{x}<br>valor = %{y:,.4g}<extra>" + meta[key]["label"] + "</extra>",
                )
            )
        ui.base_layout(
            fig,
            height=430,
            x_title="tamaño de la entrada (n)",
            y_title="operaciones (escala log)" if log_y else "operaciones",
            y_log=bool(log_y),
            hovermode="x unified",
        )
        if log_y:
            fig.update_yaxes(dtick=1)
        ui.plot(fig, key="plot_race")

    rows = []
    for key in selected:
        value = analysis.race_value(key, int(look_n))
        rows.append(
            [
                f'<strong>{meta[key]["label"]}</strong>',
                ui.big(value),
                ui.big(value / look_n) + " × n" if key != "n" else "1 × n",
            ]
        )
    ui.show_table(["Función", f"Valor en n = {look_n}", "Cociente f(n) / n"], rows, numeric_cols=[1, 2])

    if "n2" in selected and "2n" in selected:
        n_cross = next((n for n in range(2, 170) if 2**n > n * n), None)
        if n_cross:
            ui.callout(
                "insight",
                f"La exponencial <strong>2ⁿ</strong> recién supera a <strong>n²</strong> cuando n = {n_cross}. "
                "Para n chico, las constantes y los términos de menor orden pueden engañar: por eso la notación asintótica mira el largo plazo.",
                title="Cruce interesante:",
            )


def _tab_witness() -> None:
    controls, chart_col = st.columns([0.84, 2.03], gap="large")
    with controls:
        preset_key = st.selectbox(
            "Problema a demostrar",
            options=[p.key for p in analysis.BIG_O_PRESETS],
            format_func=lambda k: analysis.PRESET_BY_KEY[k].label,
            key="bigo_preset",
        )
        preset = analysis.PRESET_BY_KEY[preset_key]
        st.markdown(
            f'<div class="mini-card"><div class="label">Queremos ver si</div>'
            f'<div style="font-family:var(--mono);font-size:.9rem;line-height:1.7;color:#1B2721">'
            f'f(n) = O(g(n))<br>f(n) = {ui.esc(preset.f_latex.replace("f(n) = ", ""))}'
            f'<br>g(n) = {ui.esc(preset.g_latex.replace("g(n) = ", ""))}</div></div>',
            unsafe_allow_html=True,
        )
        st.write("")
        c = st.slider("Constante c", min_value=1.0, max_value=8.0, value=3.0, step=0.25, key="bigo_c")
        n0 = st.slider("Umbral n₀", min_value=1, max_value=160, value=5, step=1, key="bigo_n0")
        st.markdown(
            '<div class="small-muted">Buscá <strong>c</strong> y <strong>n₀</strong> tales que '
            "<strong>f(n) ≤ c · g(n)</strong> para todo <strong>n ≥ n₀</strong>. El gráfico te dice si lo lograste.</div>",
            unsafe_allow_html=True,
        )

    with chart_col:
        status = analysis.witness_status(preset, c, n0)
        needed = status["needed_n0"]
        x_max = max(50, int(n0 * 1.5) + 12)
        if needed is not None:
            x_max = max(x_max, min(300, needed + 25))
        x_max = min(x_max, 320)
        data = analysis.witness_series(preset, c, n0, x_max)
        fig = go.Figure()
        fig.add_vrect(x0=n0, x1=x_max, fillcolor=T.GREEN_SOFT, opacity=0.55, line_width=0, layer="below")
        fig.add_vline(x=n0, line=dict(color=T.GREEN, width=1.6, dash="dash"))
        fig.add_trace(
            go.Scatter(
                x=data["x"], y=data["cg"], mode="lines", name=f"c · g(n) = {ui.sp(c, 2).rstrip('0').rstrip(',')} · g(n)",
                line=dict(color=T.AMBER, width=2.8, dash="dash"),
                hovertemplate="n = %{x}<br>c·g(n) = %{y:,.2f}<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=data["x"], y=data["f"], mode="lines", name="f(n)",
                line=dict(color=T.GREEN, width=3.4),
                hovertemplate="n = %{x}<br>f(n) = %{y:,.2f}<extra></extra>",
            )
        )
        if data["inside_viol"]:
            fig.add_trace(
                go.Scatter(
                    x=data["inside_viol"], y=[preset.f_fn(n) for n in data["inside_viol"]],
                    mode="markers", name="f(n) > c·g(n) dentro de n ≥ n₀",
                    marker=dict(color=T.CORAL, size=10, line=dict(color="white", width=1.5)),
                    hovertemplate="n = %{x}<br>f(n) = %{y:,.2f} (aquí falla)<extra></extra>",
                )
            )
        if data["before_viol"]:
            fig.add_trace(
                go.Scatter(
                    x=data["before_viol"], y=[preset.f_fn(n) for n in data["before_viol"]],
                    mode="markers", name="f(n) > c·g(n) antes de n₀ (no importa)",
                    marker=dict(color="rgba(222,95,67,.35)", size=6),
                    hovertemplate="n = %{x}<br>f(n) = %{y:,.2f}<extra>fuera de la zona</extra>",
                )
            )
        fig.add_annotation(
            x=(n0 + x_max) / 2, y=1.0, yref="paper", yanchor="top", showarrow=False,
            text="zona n ≥ n₀", font=dict(color=T.GREEN, size=12, family=T.FONT_SANS),
            bgcolor="rgba(255,253,248,.75)", borderpad=3,
        )
        ui.base_layout(fig, height=400, x_title="n", y_title="valor", hovermode="closest")
        ui.plot(fig, key="plot_witness")

        if status["valid"]:
            ui.callout(
                "ok",
                f"Con <strong>c = {ui.sp(c, 2).rstrip('0').rstrip(',')}</strong> y <strong>n₀ = {n0}</strong> se cumple "
                f"f(n) ≤ c · g(n) para todo n ≥ {n0}. Entonces <strong>f(n) = O({preset.g_label})</strong>.",
                title="¡Testigos válidos!",
            )
        elif needed is None:
            ui.callout(
                "danger",
                f"Con c = {ui.sp(c, 2).rstrip('0').rstrip(',')} no alcanza para ningún n₀: el coeficiente principal de f es "
                f"<strong>{ui.sp(preset.leading_ratio, 2).rstrip('0').rstrip(',')}</strong>, así que c debe ser estrictamente mayor. "
                f"Probá con c = {ui.sp(status['min_c'] or preset.leading_ratio + 0.25, 2).rstrip('0').rstrip(',')} o más.",
                title="Todavía no:",
            )
        else:
            ui.callout(
                "warn",
                f"Con c = {ui.sp(c, 2).rstrip('0').rstrip(',')} la desigualdad recién empieza a cumplirse en "
                f"<strong>n = {needed}</strong>, pero elegiste n₀ = {n0}. Subí n₀ al menos hasta {needed} (o aumentá c).",
                title="Casi:",
            )
        g_expr = preset.g_latex.replace("g(n) = ", "")
        st.latex(
            rf"f(n) \le c\cdot g(n)\quad \forall n \ge n_0"
            rf"\qquad\Longrightarrow\qquad f(n) = O({g_expr})"
        )
    ui.stat_row(
        [
            {"k": "c elegido", "v": ui.sp(c, 2).rstrip("0").rstrip(","), "small": True, "accent": "amber"},
            {"k": "n₀ elegido", "v": str(n0), "small": True, "accent": "amber"},
            {"k": "n₀ mínimo para este c", "v": "—" if needed is None else f"≥ {needed}", "small": True, "accent": "green"},
            {"k": "menor c que funciona", "v": "—" if status["min_c"] is None else ui.sp(status["min_c"], 2).rstrip("0").rstrip(","), "small": True, "accent": "green"},
        ]
    )


def _tab_limit() -> None:
    controls, chart_col = st.columns([0.82, 2.05], gap="large")
    with controls:
        f_key = st.selectbox(
            "Función f(n)", options=[f.key for f in analysis.LIMIT_FUNCTIONS],
            format_func=lambda k: analysis.LIMIT_BY_KEY[k].label, key="lim_f", index=5,
        )
        g_key = st.selectbox(
            "Función g(n)", options=[f.key for f in analysis.LIMIT_FUNCTIONS],
            format_func=lambda k: analysis.LIMIT_BY_KEY[k].label, key="lim_g", index=4,
        )
        st.button("Invertir f y g", key="lim_swap", on_click=_swap_limit, width="stretch")
        st.markdown(
            '<div class="small-muted">Mirá el cociente <strong>f(n)/g(n)</strong>. Si tiende a 0, f crece más lento; '
            "si tiende a una constante positiva, crecen igual; si explota, f crece más rápido.</div>",
            unsafe_allow_html=True,
        )
        info = analysis.classify_limit(f_key, g_key)
        st.markdown(
            f'<div class="mini-card" style="margin-top:.5rem"><div class="label">Regla del límite</div>'
            f'<div style="font-family:var(--mono);font-size:.82rem;line-height:1.65;color:#2F3D35">'
            f'L = 0 &nbsp;→&nbsp; f = o(g)<br>0 &lt; L &lt; ∞ &nbsp;→&nbsp; f = Θ(g)<br>L = ∞ &nbsp;→&nbsp; f = ω(g)</div></div>',
            unsafe_allow_html=True,
        )

    with chart_col:
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=info["x"], y=info["ratios"], mode="lines", name=f"f(n) / g(n) = {info['f'].label} / {info['g'].label}",
                line=dict(color=T.GREEN, width=3.2),
                hovertemplate="n = %{x}<br>cociente = %{y:,.3e}<extra></extra>",
            )
        )
        if info["kind"] == "theta":
            fig.add_hline(y=info["limit_val"], line=dict(color=T.AMBER, width=2.2, dash="dash"),
                          annotation_text=f"límite = {info['limit_label']}", annotation_position="top left",
                          annotation_font_color="#8A5510")
        ratio_log = info["kind"] != "theta"
        ui.base_layout(fig, height=400, x_title="n", y_title="cociente f(n) / g(n)" + (" (escala log)" if ratio_log else ""), y_log=ratio_log, showlegend=True)
        if ratio_log:
            fig.update_yaxes(dtick=1)
        ui.plot(fig, key="plot_limit")
        ui.callout(
            "ok" if info["kind"] == "theta" else ("insight" if info["kind"] == "little-o" else "warn"),
            f"<strong>{info['relation']}</strong> · {ui.esc(info['detail'])}",
            title=f"Límite = {info['limit_label']}:",
        )

    rows = [[f"n = {n}", _fmt_ratio(r)] for n, r in info["table"]]
    ui.show_table(["Tamaño", "Cociente f(n) / g(n)"], rows, numeric_cols=[0, 1])
    frac = rf"\lim_{{n \to \infty}} \frac{{{info['f'].latex}}}{{{info['g'].latex}}} = "
    lim_tex = r"\infty" if math.isinf(info["limit_val"]) else ("0" if info["limit_val"] == 0 else f"{info['limit_val']:.4g}")
    conclusion = {
        "little-o": r"\Longrightarrow f(n) = o(g(n))",
        "theta": r"\Longrightarrow f(n) = \Theta(g(n))",
        "little-omega": r"\Longrightarrow f(n) = \omega(g(n))",
    }[info["kind"]]
    st.latex(frac + lim_tex + r"\qquad" + conclusion)


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "La notación asintótica ignora constantes y términos de menor orden porque describe la "
        "<strong>tasa de crecimiento</strong> cuando n → ∞, no el tiempo exacto. "
        "Aprender a construir el testigo (c, n₀) es aprender a demostrar, no a adivinar."
    )

    ui.section_head("Mapa conceptual", "Las tres cotas y sus fórmulas", tight=True)
    ui.mini_cards(
        [
            ("Cota superior", "O grande", "f(n) = O(g(n)) si f no crece más rápido que g. Es la cota que más se usa para decir «este algoritmo tarda como mucho…»."),
            ("Cota inferior", "Ω grande", "f(n) = Ω(g(n)) si f crece al menos tan rápido como g. Sirve para demostrar que un algoritmo (o un problema) no se puede resolver más rápido."),
            ("Cota ajustada", "Θ grande", "f(n) = Θ(g(n)) si f = O(g(n)) y f = Ω(g(n)). Es la descripción más precisa: crecimiento del mismo orden."),
        ],
        cols=3,
    )

    row1 = st.columns(2, gap="medium")
    with row1[0]:
        ui.formula_card(
            "Cota superior",
            r"f(n) = O(g(n)) \iff \exists\, c, n_0 > 0 \;:\; 0 \le f(n) \le c\cdot g(n)\quad \forall n \ge n_0",
            "c y n₀ son los <strong>testigos</strong>: una constante y un umbral a partir de los cuales la desigualdad siempre se cumple.",
        )
    with row1[1]:
        ui.formula_card(
            "Cota inferior",
            r"f(n) = \Omega(g(n)) \iff \exists\, c, n_0 > 0 \;:\; 0 \le c\cdot g(n) \le f(n)\quad \forall n \ge n_0",
            "Es la desigualdad inversa: g(n) queda por debajo de f(n), salvo una constante, para todo n suficientemente grande.",
        )
    row2 = st.columns(2, gap="medium")
    with row2[0]:
        ui.formula_card(
            "Cota ajustada",
            r"f(n) = \Theta(g(n)) \iff f(n) = O(g(n)) \;\wedge\; f(n) = \Omega(g(n))",
            "Θ es una relación de equivalencia entre tasas de crecimiento: 3n² + 5n + 2 = Θ(n²).",
        )
    with row2[1]:
        ui.formula_card(
            "Regla práctica: el límite",
            r"\lim_{n\to\infty}\frac{f(n)}{g(n)} = L \;\Rightarrow\; \begin{cases} L=0 & f=o(g) \\ 0<L<\infty & f=\Theta(g) \\ L=\infty & f=\omega(g) \end{cases}",
            "Cuando el límite existe, clasificar es inmediato. Ojo: la regla es suficiente, no la única forma de demostrar una cota.",
        )
    ui.callout(
        "tip",
        "Jerarquía para memorizar (de menor a mayor crecimiento): "
        "<strong>1 ≺ log n ≺ √n ≺ n ≺ n log n ≺ n² ≺ n³ ≺ 2ⁿ ≺ n!</strong>. "
        "Y tres reflejos: soltá constantes, quedate con el término dominante y recordá que log₂ n y log₁₀ n son Θ(log n) (cambian por una constante).",
        title="Reglas de bolsillo",
    )

    ui.section_head("Simulaciones", "Tres formas de manipular el crecimiento", "Elegí una pestaña, movés un control y el gráfico responde.")
    active = ui.sim_tabs(["Carrera de funciones", "Testigo Big-O", "Límite y clasificación"], "sim_asintotica")
    if active == 0:
        _tab_race()
    elif active == 1:
        _tab_witness()
    else:
        _tab_limit()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "asintotica_1",
            "Sea f(n) = 3n² + 5n + 2. ¿Cuál afirmación es correcta?",
            [
                "f(n) = O(n) porque el término 5n es el que más pesa.",
                "f(n) = Θ(n²) porque f(n)/n² tiende a 3, una constante positiva.",
                "f(n) = Ω(n³) porque crece muy rápido.",
                "f(n) = o(n²) porque 5n + 2 es menor que 3n².",
            ],
            1,
            "El cociente f(n)/n² tiende a 3. Como 0 < 3 < ∞, f(n) = Θ(n²): en particular también es O(n²) y Ω(n²).",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
