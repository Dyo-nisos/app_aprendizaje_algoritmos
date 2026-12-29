"""Topic 05: exact string matching."""

from __future__ import annotations

import html as _html

import plotly.graph_objects as go
import streamlit as st

from algorithms import text as algo
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "texto"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

ALGO_COLORS = {
    "naive": T.AMBER,
    "kmp": T.GREEN,
    "rabin_karp": T.BLUE,
    "boyer_moore": T.CORAL,
}


def _align_delta(delta: int, total: int) -> None:
    cur = int(st.session_state.get("align_step", 0))
    st.session_state["align_step"] = max(0, min(total - 1, cur + delta))


def _tab_comparator(runs: dict, matches: list[int], text: str, pattern: str) -> None:
    m = len(pattern)
    if matches:
        pos = ", ".join(str(p) for p in matches)
        ui.callout(
            "ok",
            f"<strong>{len(matches)} coincidencia{'s' if len(matches) != 1 else ''}</strong> "
            f"en {'las posiciones' if len(matches) != 1 else 'la posición'} "
            f"<strong>{pos}</strong> (índices base 0; se permiten solapamientos).",
            title="Resultado:",
        )
    else:
        ui.callout("warn", "El patrón no aparece en el texto. Igual podés comparar cuánto trabajó cada algoritmo.", title="Sin coincidencias:")
    st.markdown(f'<div class="match-text">{algo.highlight_matches_html(text, matches, m)}</div>', unsafe_allow_html=True)

    names = list(algo.ALGORITHM_LABELS)
    comps = [runs[n]["comparisons"] for n in names]
    alignments = [runs[n]["alignments"] for n in names]
    fig = go.Figure(
        go.Bar(
            x=[algo.ALGORITHM_LABELS[n] for n in names], y=comps,
            marker=dict(color=[ALGO_COLORS[n] for n in names], line=dict(width=0)),
            text=[str(c) for c in comps], textposition="outside", cliponaxis=False,
            hovertemplate="%{x}<br>comparaciones de caracteres = %{y}<extra></extra>",
        )
    )
    ui.base_layout(fig, height=320, y_title="comparaciones de caracteres", showlegend=False)
    fig.update_yaxes(rangemode="tozero", dtick=5 if max(comps or [0]) > 15 else 2)
    ui.plot(fig, key="plot_text_comparisons")

    best = min(comps) if comps else 0
    rows = []
    for n in names:
        tag = ' <span class="tag">mejor en este caso</span>' if runs[n]["comparisons"] == best and best > 0 else ""
        rows.append([
            f"<strong>{algo.ALGORITHM_LABELS[n]}</strong>{tag}",
            str(len(runs[n]["matches"])),
            str(runs[n]["comparisons"]),
            str(runs[n]["alignments"]),
        ])
    ui.show_table(["Algoritmo", "Coincidencias", "Comparaciones de caracteres", "Alineaciones / ventanas"], rows, numeric_cols=[1, 2, 3])
    ui.callout(
        "tip",
        "Las <strong>comparaciones de caracteres</strong> no son todo el costo. Rabin-Karp hace además un cálculo de hash por ventana "
        "(O(1) por corrimiento con hash rodante) y solo compara caracteres cuando los hashes coinciden; por eso suele mostrar pocas comparaciones "
        "aunque haya revisado todas las ventanas. En el peor caso, si todos los hashes colisionan, puede llegar a O(nm).",
        title="Cuidado al leer el gráfico:",
    )


def _tab_step(runs: dict, text: str, pattern: str) -> None:
    c1, c2 = st.columns([1.0, 1.4], vertical_alignment="bottom", gap="large")
    with c1:
        key = st.selectbox(
            "Algoritmo para mirar paso a paso", options=list(algo.ALGORITHM_LABELS),
            format_func=lambda k: algo.ALGORITHM_LABELS[k], key="align_algo",
        )
    result = runs[key]
    steps = result["steps"]
    if not steps:
        with c2:
            st.write("")
        ui.callout("warn", "No hay alineaciones para mostrar: el patrón es más largo que el texto o alguno está vacío.")
        return
    total = len(steps)
    signature = (key, text, pattern)
    if st.session_state.get("align_sig") != signature:
        st.session_state["align_sig"] = signature
        st.session_state["align_step"] = 0
    if st.session_state.get("align_step", 0) > total - 1:
        st.session_state["align_step"] = total - 1

    nav_prev, nav_next, nav_slider = st.columns([0.24, 0.24, 1.52], vertical_alignment="bottom", gap="small")
    with nav_prev:
        st.button("◀ Anterior", key="align_prev", on_click=_align_delta, args=(-1, total),
                  disabled=st.session_state.get("align_step", 0) <= 0, width="stretch")
    with nav_next:
        st.button("Siguiente ▶", key="align_next", on_click=_align_delta, args=(1, total),
                  disabled=st.session_state.get("align_step", 0) >= total - 1, width="stretch")
    with nav_slider:
        idx = st.slider("Intento / alineación", min_value=0, max_value=total - 1, step=1, key="align_step")
    step = steps[int(idx)]
    st.markdown(algo.alignment_html(text, pattern, step), unsafe_allow_html=True)
    ui.legend_row([("Coincide", "#2F8F7A"), ("Falla", T.CORAL), ("Ventana examinada", "rgba(240,162,46,.35)"), ("Fuera de la ventana", "rgba(255,255,255,.08)")])
    ui.callout("ok" if step["match"] else "tip", ui.esc(step["message"]), title=f"Alineación en la posición {step['start']}:")
    ui.stat_row(
        [
            {"k": "Alineación", "v": f"{int(idx) + 1} / {total}", "small": True, "accent": "blue"},
            {"k": "Posición de inicio", "v": str(step["start"]), "small": True, "accent": "green"},
            {"k": "Comparaciones acumuladas", "v": str(sum(len(s["compared"]) for s in steps[: int(idx) + 1])), "small": True, "accent": "amber"},
            {"k": "Próximo salto", "v": f"+{step['shift']}", "small": True, "accent": "coral", "s": "cuánto avanza el patrón"},
        ]
    )
    if key == "kmp":
        ui.callout(
            "insight",
            "Fijate que en KMP el índice del texto nunca retrocede: cuando falla una comparación, el patrón se corre usando π "
            "y los caracteres que ya sabíamos que coincidían se reutilizan. Por eso el total de comparaciones es O(n + m).",
            title="Lo importante de KMP:",
        )
    elif key == "boyer_moore":
        ui.callout(
            "insight",
            "Boyer-Moore compara el patrón desde el final y usa la última aparición del carácter que falló para saltar varios lugares. "
            "En textos reales suele saltar mucho; su peor caso teórico sigue siendo O(nm).",
            title="Lo importante de Boyer-Moore:",
        )


def _tab_kmp(text: str, pattern: str) -> None:
    m = len(pattern)
    pi = algo.prefix_function(pattern)
    j_key = "kmp_j"
    if m <= 1:
        fallback = 0
        j = 0
        if j_key in st.session_state:
            del st.session_state[j_key]
    else:
        if j_key in st.session_state and st.session_state[j_key] > m - 1:
            st.session_state[j_key] = m - 1
        st.session_state.setdefault(j_key, m - 1)
        j = st.slider("Si falla la comparación en la posición j del patrón", min_value=1, max_value=m - 1, step=1, key=j_key)
        fallback = pi[int(j) - 1]
    cells = []
    for i, ch in enumerate(pattern):
        cls = "pi-cell"
        if m > 1 and i == j:
            cls += " active"
        elif m > 1 and i < fallback:
            cls += " prefix"
        shown = _html.escape(ch) if ch != " " else "␣"
        cells.append(
            f'<div class="{cls}"><div class="pi-top">i = {i}</div><div class="pi-ch">{shown}</div>'
            f'<div class="pi-val">π = {pi[i]}</div></div>'
        )
    st.markdown('<div class="formula-label">Tabla π del patrón actual</div>', unsafe_allow_html=True)
    st.markdown('<div class="pi-grid">' + "".join(cells) + "</div>", unsafe_allow_html=True)
    if m <= 1:
        ui.callout("tip", "Con un patrón de longitud 1 no hay prefijo propio que reutilizar: π[0] = 0 y KMP avanza de a un carácter.")
    else:
        prefix_txt = pattern[:fallback] if fallback else "—"
        fallback_txt = pattern[fallback] if fallback < m else "—"
        ui.callout(
            "insight",
            f"Si falla comparando <strong>P[{int(j)}] = '{ui.esc(pattern[int(j)])}'</strong> (j = {int(j)}), "
            f"KMP reutiliza <strong>π[{int(j) - 1}] = {fallback}</strong>. "
            f"El prefijo <strong>{ui.esc(prefix_txt)}</strong> ya coincide con el sufijo anterior, "
            f"así que el próximo intento arranca comparando el texto contra <strong>P[{fallback}] = '{ui.esc(fallback_txt)}'</strong>, "
            "sin retroceder en el texto. Las celdas verdes son el prefijo reutilizado; la roja, la posición que falló.",
            title="Qué significa π:",
        )
    pi_rows = [[f"<strong>{i}</strong>", f"<code>{ui.esc(pattern[: i + 1])}</code>", str(pi[i]),
                f"<code>{ui.esc(pattern[:pi[i]])}</code>" if pi[i] > 0 else "—"] for i in range(m)]
    ui.show_table(["i", "Prefijo P[0..i]", "π[i]", "Prefijo propio más largo = sufijo"], pi_rows, numeric_cols=[0, 2])
    st.latex(
        r"\pi[i] = \max\{\,k < i+1 \;:\; P[0..k-1] = P[i-k+1..i]\,\}"
        r"\qquad\text{y al fallar en } j>0:\quad j \leftarrow \pi[j-1]"
    )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "Buscar un patrón P de largo m dentro de un texto T de largo n parece trivial, pero la diferencia entre "
        "<strong>O(nm)</strong> y <strong>O(n+m)</strong> es enorme cuando el texto es grande. La clave es no volver a comparar "
        "lo que ya sabíamos que coincidía."
    )

    ui.section_head("Mapa conceptual", "Cuatro algoritmos, cuatro ideas", tight=True)
    ui.mini_cards(
        [
            ("Fuerza bruta", "Naive", "Prueba el patrón en cada posición y compara carácter a carácter. Fácil de escribir, pero en el peor caso (texto 'aaaa…', patrón 'aaab') repite casi todo el trabajo: O((n−m+1)·m)."),
            ("Reutilizar prefijos", "KMP", "Calcula la función π del patrón: el prefijo propio más largo que también es sufijo. Cuando falla, salta a π[j−1] sin retroceder en el texto: O(n+m)."),
            ("Hashes rodantes", "Rabin-Karp", "Asigna un hash a cada ventana de largo m y lo actualiza en O(1) al correrse. Si el hash coincide, verifica carácter a carácter. Esperado O(n+m)."),
            ("Comparar desde el final", "Boyer-Moore", "Compara el patrón de derecha a izquierda y salta según la última aparición del carácter que falló. Muy rápido en la práctica; peor caso O(nm)."),
        ],
        cols=4,
    )
    row = st.columns(2, gap="medium")
    with row[0]:
        ui.formula_card(
            "KMP: función de prefijos y salto",
            r"\begin{gathered}"
            r"\pi[i] = \max\{\,k < i+1 : P[0..k-1] = P[i-k+1..i]\,\} \\[3pt]"
            r"\text{al fallar en } j>0:\quad j \leftarrow \pi[j-1]"
            r"\end{gathered}",
            "π[i] es el largo del prefijo propio más largo de P[0..i] que también es sufijo. Cada carácter del texto se compara una cantidad amortizada constante de veces.",
        )
    with row[1]:
        ui.formula_card(
            "Rabin-Karp: hash rodante",
            r"h_{s+1} = \left(d\,(h_s - T[s]\,d^{m-1}) + T[s+m]\right)\bmod q",
            "d es la base y q un módulo primo grande. El hash de la ventana siguiente se calcula en O(1) a partir del anterior; si los hashes coinciden, se verifica la ventana.",
        )

    ui.show_table(
        ["Algoritmo", "Mejor caso", "Caso promedio", "Peor caso", "Espacio extra", "Idea clave"],
        [
            ["<strong>Naive</strong>", "O(n)", "O(n·m)", '<span class="tag coral">O(n·m)</span>', "O(1)", "Prueba cada alineación."],
            ["<strong>KMP</strong>", "O(n)", "O(n+m)", '<span class="tag">O(n+m)</span>', "O(m)", "π reutiliza prefijos; el texto no retrocede."],
            ["<strong>Rabin-Karp</strong>", "O(n+m)", "O(n+m) esperado", '<span class="tag amber">O(n·m)</span>', "O(1)", "Hash rodante + verificación."],
            ["<strong>Boyer-Moore</strong>", "O(n/m)", "Sublineal en la práctica", '<span class="tag amber">O(n·m)</span>', "O(|Σ| + m)", "Saltos con la última aparición."],
        ],
    )

    ui.section_head("Simulaciones", "Elegí un texto y un patrón, y mirá quién gana", "Los dos campos se comparten entre las tres pestañas. Se distingue mayúsculas de minúsculas.")
    inp1, inp2 = st.columns([1.55, 0.95], gap="medium")
    with inp1:
        text_in = st.text_input("Texto T", value=st.session_state.get("search_text", "abracadabra, abracadabro y abracadabra."), key="search_text", max_chars=90)
    with inp2:
        pattern_in = st.text_input("Patrón P", value=st.session_state.get("search_pattern", "abracadabra"), key="search_pattern", max_chars=24)
    text_val = str(text_in)
    pattern_val = str(pattern_in)
    if not pattern_val:
        ui.callout("warn", "Ingresá un patrón no vacío para buscar.")
        ui.topic_nav_footer(TOPIC_ID)
        return
    if not text_val:
        ui.callout("warn", "Ingresá un texto no vacío para buscar.")
        ui.topic_nav_footer(TOPIC_ID)
        return
    runs = algo.run_all_searches(text_val, pattern_val)
    matches = runs["naive"]["matches"]

    active = ui.sim_tabs(["Comparador", "Alineación paso a paso", "KMP: tabla π"], "sim_texto")
    if active == 0:
        _tab_comparator(runs, matches, text_val, pattern_val)
    elif active == 1:
        _tab_step(runs, text_val, pattern_val)
    else:
        _tab_kmp(text_val, pattern_val)

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "texto_1",
            "En KMP, el patrón es «ababaca» (π = [0, 0, 1, 2, 3, 0, 1]) y la comparación falla en la posición j = 4. ¿A qué posición del patrón salta KMP?",
            ["A j = 0, porque hay que empezar de nuevo.", "A j = 1, porque π[4] = 1.", "A j = 3, porque π[3] = 2.", "A j = 2, porque π[j − 1] = π[3] = 2."],
            3,
            "Al fallar en j, KMP reemplaza j por π[j−1]. Como j = 4, usa π[3] = 2: los dos primeros caracteres «ab» ya coinciden con el sufijo del texto leído, y no hay que retroceder en el texto.",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
