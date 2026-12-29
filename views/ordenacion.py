"""Topic 03: searching and internal sorting."""

from __future__ import annotations

import math
import random

import plotly.graph_objects as go
import streamlit as st

from algorithms import sorting
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "ordenacion"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

PATTERN_LABELS = {
    "random": "Aleatorio",
    "sorted": "Ya ordenado",
    "reversed": "Invertido",
    "almost": "Casi ordenado",
}


def _sort_fill(kind: str) -> None:
    if kind == "random":
        values = [random.randint(5, 99) for _ in range(8)]
    elif kind == "almost":
        values = list(range(10, 90, 10))
        values[3], values[4] = values[4], values[3]
    elif kind == "reversed":
        values = list(range(80, 0, -10))
    else:
        values = [38, 27, 43, 3, 9, 82, 10, 14]
    st.session_state["sort_data_text"] = ", ".join(str(v) for v in values)
    st.session_state["sort_step"] = 0


def _sort_delta(delta: int, total: int) -> None:
    current = int(st.session_state.get("sort_step", 0))
    st.session_state["sort_step"] = max(0, min(total - 1, current + delta))


def _search_delta(delta: int, total: int) -> None:
    current = int(st.session_state.get("search_step", 0))
    st.session_state["search_step"] = max(0, min(total - 1, current + delta))


@st.cache_data(show_spinner=False)
def _benchmark(pattern: str) -> list[dict]:
    return sorting.benchmark_data(pattern)


def _step_colors(step: dict, n: int) -> list[str]:
    colors = [T.SAGE for _ in range(n)]
    for i in step["sorted"]:
        if 0 <= i < n:
            colors[i] = T.GREEN
    for i in step["special"]:
        if 0 <= i < n:
            colors[i] = T.CORAL
    for i in step["compare"]:
        if 0 <= i < n:
            colors[i] = T.AMBER
    return colors


def _tab_sort_lab() -> None:
    st.session_state.setdefault("sort_data_text", "38, 27, 43, 3, 9, 82, 10, 14")
    st.session_state.setdefault("sort_step", 0)

    c1, c2, c3, c4, c5 = st.columns([1.22, 1.65, 0.62, 0.78, 0.68], vertical_alignment="bottom", gap="small")
    with c1:
        algo = st.selectbox("Algoritmo", options=list(sorting.SORT_INFO), format_func=lambda k: sorting.SORT_INFO[k]["label"], key="sort_algo")
    with c2:
        raw = st.text_input("Datos (separados por coma)", key="sort_data_text", max_chars=120)
    with c3:
        st.button("Aleatorio", key="sort_rand", on_click=_sort_fill, args=("random",), width="stretch")
    with c4:
        st.button("Casi ordenado", key="sort_almost", on_click=_sort_fill, args=("almost",), width="stretch")
    with c5:
        st.button("Invertido", key="sort_rev", on_click=_sort_fill, args=("reversed",), width="stretch")

    values, error = ui.parse_int_list(raw, minimum=-999, maximum=999, limit=12)
    if error:
        ui.callout("warn", error)
        return
    steps = sorting.sort_steps(algo, values)
    total = len(steps)
    signature = (algo, tuple(values))
    if st.session_state.get("sort_sig") != signature:
        st.session_state["sort_sig"] = signature
        st.session_state["sort_step"] = 0
    if st.session_state.get("sort_step", 0) > total - 1:
        st.session_state["sort_step"] = total - 1

    nav_prev, nav_next, nav_slider = st.columns([0.24, 0.24, 1.52], vertical_alignment="bottom", gap="small")
    with nav_prev:
        st.button("◀ Anterior", key="sort_prev", on_click=_sort_delta, args=(-1, total), disabled=st.session_state.get("sort_step", 0) <= 0, width="stretch")
    with nav_next:
        st.button("Siguiente ▶", key="sort_next", on_click=_sort_delta, args=(1, total), disabled=st.session_state.get("sort_step", 0) >= total - 1, width="stretch")
    with nav_slider:
        step_idx = st.slider("Paso del algoritmo", min_value=0, max_value=total - 1, step=1, key="sort_step")
    step = steps[int(step_idx)]
    is_done = step_idx == total - 1
    info = sorting.SORT_INFO[algo]

    ui.stat_row(
        [
            {"k": "Paso", "v": f"{int(step_idx) + 1} / {total}", "small": True, "accent": "blue"},
            {"k": "Comparaciones", "v": ui.sp(step["comps"]), "small": True, "accent": "amber"},
            {"k": "Movimientos", "v": ui.sp(step["moves"]), "small": True, "accent": "coral"},
            {"k": "Estado", "v": "Ordenado" if is_done else "En proceso", "small": True, "cls": "green" if is_done else "", "accent": "green" if is_done else "gray"},
        ]
    )
    colors = _step_colors(step, len(values))
    fig = go.Figure(
        go.Bar(
            x=list(range(len(values))), y=step["arr"], marker=dict(color=colors, line=dict(width=0)),
            text=[str(v) for v in step["arr"]], textposition="outside", cliponaxis=False,
            textfont=dict(size=13, color=T.INK),
            hovertemplate="índice %{x}<br>valor = %{y}<extra></extra>",
        )
    )
    ui.base_layout(fig, height=350, x_title="índice del arreglo (base 0)", y_title="valor", showlegend=False)
    fig.update_xaxes(tickmode="array", tickvals=list(range(len(values))), ticktext=[str(i) for i in range(len(values))], showgrid=False)
    fig.update_yaxes(showgrid=True)
    ui.plot(fig, key="plot_sort_bars")
    ui.legend_row([("Comparando / segmento activo", T.AMBER), ("Intercambio / escritura / pivote", T.CORAL),
                   ("En su lugar final / segmento fusionado", T.GREEN), ("Sin tocar todavía", T.SAGE)])
    ui.callout("ok" if is_done else "tip", ui.esc(step["msg"]), title="Paso actual:")
    ui.callout(
        "insight",
        f"<strong>{ui.esc(info['label'])}:</strong> {ui.esc(info['idea'])} "
        f"<br><span class='tag'>Mejor {info['best']}</span> <span class='tag amber'>Promedio {info['average']}</span> "
        f"<span class='tag coral'>Peor {info['worst']}</span> <span class='tag gray'>Espacio {info['space']}</span> "
        f"<span class='tag blue'>Estable: {info['stable']}</span>",
        title="Idea del algoritmo:",
    )


def _tab_benchmark() -> None:
    c1, c2, c3 = st.columns([1.2, 1.2, 0.9], vertical_alignment="bottom")
    with c1:
        pattern = st.selectbox("Tipo de entrada", options=list(PATTERN_LABELS), format_func=lambda k: PATTERN_LABELS[k], key="bench_pattern")
    with c2:
        metric = st.radio("Medir", ["Comparaciones", "Movimientos"], horizontal=True, key="bench_metric", label_visibility="collapsed")
    with c3:
        log_y = st.toggle("Escala logarítmica", value=False, key="bench_logy")
    rows = _benchmark(pattern)
    metric_key = "comparisons" if metric == "Comparaciones" else "moves"

    fig = go.Figure()
    for algo, info in sorting.SORT_INFO.items():
        pts = sorted((r["n"], r[metric_key]) for r in rows if r["algo"] == algo)
        fig.add_trace(
            go.Scatter(
                x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines+markers", name=info["label"],
                line=dict(color=info["color"], width=2.8), marker=dict(size=6.5, line=dict(color="#FFFDF8", width=1)),
                hovertemplate="n = %{x}<br>%{y:,} " + metric.lower() + "<extra>" + info["label"] + "</extra>",
            )
        )
    ui.base_layout(
        fig, height=440, x_title="tamaño del arreglo n (escala log₂)", y_title=metric.lower() + " (escala log)" if log_y else metric.lower(),
        y_log=bool(log_y), x_log=True,
    )
    fig.update_xaxes(tickmode="array", tickvals=[8, 16, 32, 64, 128, 256], ticktext=["8", "16", "32", "64", "128", "256"])
    ui.plot(fig, key="plot_benchmark")

    insights = {
        "random": "Con datos aleatorios, merge sort y heap sort se mantienen cerca de n log n; quick sort promedio hace más comparaciones que merge pero suele ser muy rápido en la práctica por su buena localidad de memoria.",
        "sorted": "Con datos ya ordenados pasan dos cosas opuestas: inserción y burbuja optimizada hacen solo n − 1 comparaciones, mientras que quick sort con pivote al final se degrada a Θ(n²) porque la partición queda totalmente desbalanceada.",
        "reversed": "Con datos invertidos, inserción y burbuja hacen su peor trabajo (Θ(n²)), selección sigue igual, y quick sort con pivote al final también cae en Θ(n²). Merge y heap no se inmutan.",
        "almost": "Con datos casi ordenados, inserción y burbuja optimizada aprovechan la estructura y bajan cerca de O(n). Es el caso típico donde un algoritmo O(n²) le gana a uno O(n log n) para n chico.",
    }
    ui.callout("insight", insights[pattern], title="Qué mirar:")

    n_max = max(r["n"] for r in rows)
    table_rows = []
    for algo in sorted(sorting.SORT_INFO, key=lambda a: next(r[metric_key] for r in rows if r["algo"] == a and r["n"] == n_max)):
        r = next(r for r in rows if r["algo"] == algo and r["n"] == n_max)
        info = sorting.SORT_INFO[algo]
        table_rows.append([f"<strong>{info['label']}</strong>", f'<span class="tag gray">{info["best"]}</span>', f'<span class="tag amber">{info["average"]}</span>',
                           f'<span class="tag coral">{info["worst"]}</span>', ui.sp(r[metric_key])])
    ui.show_table(["Algoritmo", "Mejor caso", "Promedio", "Peor caso", f"{metric} con n = {n_max} ({PATTERN_LABELS[pattern].lower()})"],
                  table_rows, numeric_cols=[4])


def _search_colors(step: dict, arr: list[int], algo: str) -> list[str]:
    n = len(arr)
    colors = ["#B7D8CC" for _ in range(n)]
    if algo == "binaria":
        lo, hi = step["low"], step["high"]
        for i in range(n):
            if not (lo <= i <= hi):
                colors[i] = "#E9E3D7"
        if step["index"] is not None:
            colors[step["index"]] = T.GREEN if step["found"] else T.CORAL
    else:
        for i in step["checked"]:
            if 0 <= i < n:
                colors[i] = "#D8D2C6"
        if step["index"] is not None:
            colors[step["index"]] = T.GREEN if step["found"] else T.AMBER
    return colors


def _tab_search() -> None:
    c1, c2 = st.columns([1.0, 1.4], vertical_alignment="bottom")
    with c1:
        n = st.slider("Tamaño del arreglo ordenado", min_value=8, max_value=48, value=32, step=4, key="search_n")
    arr = sorting.make_search_array(int(n))
    missing = arr[-1] + 7 if arr else 1
    options = arr + [missing]
    key = "search_target"
    if key in st.session_state and st.session_state[key] not in options:
        del st.session_state[key]
    default_target = arr[max(0, min(len(arr) - 1, int(len(arr) * 0.72)))]
    with c2:
        target = st.selectbox(
            "Valor a buscar", options=options,
            format_func=lambda v: f"{v}  (no está en el arreglo)" if v == missing and v not in arr else str(v),
            index=options.index(default_target), key=key,
        )
    algo_label = st.radio("Algoritmo de búsqueda", ["Lineal", "Binaria"], horizontal=True, key="search_algo")
    algo = "lineal" if algo_label == "Lineal" else "binaria"
    lin = sorting.linear_search_steps(arr, int(target))
    bin_ = sorting.binary_search_steps(arr, int(target))
    result = lin if algo == "lineal" else bin_
    steps = result["steps"]
    total = len(steps)
    signature = (tuple(arr), int(target), algo)
    if st.session_state.get("search_sig") != signature:
        st.session_state["search_sig"] = signature
        st.session_state["search_step"] = 0
    if st.session_state.get("search_step", 0) > total - 1:
        st.session_state["search_step"] = total - 1

    nav_prev, nav_next, nav_slider = st.columns([0.24, 0.24, 1.52], vertical_alignment="bottom", gap="small")
    with nav_prev:
        st.button("◀ Anterior", key="search_prev", on_click=_search_delta, args=(-1, total), disabled=st.session_state.get("search_step", 0) <= 0, width="stretch")
    with nav_next:
        st.button("Siguiente ▶", key="search_next", on_click=_search_delta, args=(1, total), disabled=st.session_state.get("search_step", 0) >= total - 1, width="stretch")
    with nav_slider:
        idx = st.slider("Paso de la búsqueda", min_value=0, max_value=total - 1, step=1, key="search_step")
    step = steps[int(idx)]
    colors = _search_colors(step, arr, algo)
    fig = go.Figure(
        go.Bar(
            x=list(range(len(arr))), y=arr, marker=dict(color=colors, line=dict(width=0)),
            hovertemplate="índice %{x}<br>valor = %{y}<extra></extra>",
        )
    )
    ui.base_layout(fig, height=340, x_title="índice del arreglo (ordenado)", y_title="valor", showlegend=False)
    if len(arr) <= 24:
        fig.update_traces(text=[str(v) for v in arr], textposition="outside", cliponaxis=False, textfont=dict(size=11, color=T.INK))
    else:
        fig.update_xaxes(tickmode="array", tickvals=list(range(0, len(arr), 4)), ticktext=[str(i) for i in range(0, len(arr), 4)])
    ui.plot(fig, key="plot_search")
    if algo == "binaria":
        ui.legend_row([("Dentro del intervalo activo", "#B7D8CC"), ("Descartado", "#E9E3D7"), ("Centro comparado", T.CORAL), ("Encontrado", T.GREEN)])
    else:
        ui.legend_row([("Sin revisar", "#B7D8CC"), ("Ya descartado", "#D8D2C6"), ("Comparado ahora", T.AMBER), ("Encontrado", T.GREEN)])
    ui.callout("ok" if step["found"] else "tip", ui.esc(step["msg"]), title="Paso actual:")
    lin_comps, bin_comps = lin["comparisons"], bin_["comparisons"]
    ratio = (lin_comps / bin_comps) if bin_comps else 0.0
    ui.stat_row(
        [
            {"k": "Búsqueda lineal", "v": f"{lin_comps} comp.", "small": True, "accent": "amber", "s": "O(n) en el peor caso"},
            {"k": "Búsqueda binaria", "v": f"{bin_comps} comp.", "small": True, "accent": "green", "s": "O(log n)"},
            {"k": "Cota teórica binaria", "v": f"⌈log₂(n+1)⌉ = {math.ceil(math.log2(len(arr) + 1))}", "small": True, "accent": "blue"},
            {"k": "Veces más rápida", "v": f"{ui.sp(ratio, 1)}×", "small": True, "accent": "coral", "s": "según las comparaciones de esta búsqueda"},
        ]
    )
    ui.callout(
        "tip",
        "La búsqueda binaria solo es válida si el arreglo está ordenado. Cada comparación descarta la mitad del intervalo: "
        "por eso su recurrencia es T(n) = T(n/2) + 1, que da Θ(log n).",
        title="No olvidar:",
    )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "Ordenar es mucho más que elegir un algoritmo O(n log n): importa el tipo de entrada, la estabilidad, la memoria y cuántas veces movés datos. "
        "La cota inferior <strong>Ω(n log n)</strong> dice que ningún algoritmo de ordenación por comparación puede ser asintóticamente mejor que eso."
    )

    ui.section_head("Mapa conceptual", "Cotas, algoritmos y búsqueda", tight=True)
    ui.mini_cards(
        [
            ("Cota inferior", "¿Por qué n log n?", "Un algoritmo de ordenación por comparación forma un árbol de decisión con n! hojas. Un árbol binario de altura h tiene a lo sumo 2^h hojas, así que h ≥ log₂(n!) = Ω(n log n)."),
            ("Búsqueda", "Lineal vs. binaria", "La búsqueda lineal revisa hasta n elementos; la binaria necesita orden y descarta la mitad en cada paso: T(n) = T(n/2) + 1 = Θ(log n)."),
            ("Práctica", "Constantes y estabilidad", "Para n chico, inserción suele ganarle a merge. Si dos elementos iguales deben conservar su orden relativo, necesitás un algoritmo estable."),
        ],
        cols=3,
    )
    row = st.columns(2, gap="medium")
    with row[0]:
        ui.formula_card(
            "Cota inferior de la ordenación por comparación",
            r"h \ge \log_2(n!) = \sum_{k=1}^{n}\log_2 k = \Omega(n\log n)",
            "Stirling: log₂(n!) = n log₂ n − n log₂ e + O(log n). Cualquier algoritmo basado en comparaciones necesita Ω(n log n) comparaciones en el peor caso.",
        )
    with row[1]:
        ui.formula_card(
            "Búsqueda binaria",
            r"T(n) = T\!\left(\frac{n}{2}\right) + 1 \;\Longrightarrow\; T(n) = \Theta(\log n)",
            "Requisito: el arreglo debe estar ordenado. Comparar con la búsqueda lineal, que en el peor caso hace n comparaciones.",
        )

    ui.section_head("Comparativa rápida", "Los seis algoritmos de la simulación", tight=True)
    rows = []
    for key, info in sorting.SORT_INFO.items():
        rows.append([
            f"<strong>{info['label']}</strong>",
            f'<span class="tag gray">{info["best"]}</span>',
            f'<span class="tag amber">{info["average"]}</span>',
            f'<span class="tag coral">{info["worst"]}</span>',
            info["space"],
            info["stable"],
        ])
    ui.show_table(["Algoritmo", "Mejor", "Promedio", "Peor", "Espacio", "¿Estable?"], rows)

    ui.section_head("Simulaciones", "Tres laboratorios para ordenar y buscar", "Cambiá los datos, el algoritmo o el patrón de entrada y comparí lo que pasa.")
    active = ui.sim_tabs(["Ordenar paso a paso", "Costo comparado", "Búsqueda binaria"], "sim_ordenacion")
    if active == 0:
        _tab_sort_lab()
    elif active == 1:
        _tab_benchmark()
    else:
        _tab_search()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "ordenacion_1",
            "Ordenás un arreglo que ya viene ordenado con quick sort usando pivote al final (partición de Lomuto). ¿Qué pasa?",
            [
                "Termina en O(n log n) porque el pivote siempre queda bien ubicado.",
                "Termina en O(n) porque no hay intercambios.",
                "Se degrada a Θ(n²) porque la partición separa un solo elemento del resto en cada paso.",
                "No termina si hay elementos repetidos.",
            ],
            2,
            "Con el pivote al final y datos ya ordenados, el pivote es el mayor: la partición deja n−1 elementos de un lado y 0 del otro. La recurrencia es T(n)=T(n−1)+Θ(n) = Θ(n²).",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
