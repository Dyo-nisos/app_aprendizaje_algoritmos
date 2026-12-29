"""Topic 08: computational complexity, P vs NP and NP-completeness."""

from __future__ import annotations

import math

import plotly.graph_objects as go
import streamlit as st

from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "complejidad"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

WEIGHTS = [3, 8, 2, 7, 11, 5, 13, 4, 9, 6, 14, 1, 10, 12, 15, 16, 17, 18]


def _load_certificate(labels: list[str]) -> None:
    st.session_state["np_cert"] = list(labels)


def _clear_certificate() -> None:
    st.session_state["np_cert"] = []


def _world_svg(mode: str) -> str:
    if mode == "A":
        dots = "".join(
            f'<circle cx="{x}" cy="{y}" r="9" fill="#DE5F43" stroke="#FFFDF8" stroke-width="2"/>'
            for x, y in [(408, 185), (430, 172), (452, 187), (416, 207), (442, 211)]
        )
        return f"""
        <svg viewBox="0 0 560 340" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Diagrama del mundo P distinto de NP">
          <defs>
            <radialGradient id="npFill" cx="40%" cy="40%" r="80%"><stop offset="0%" stop-color="#F4F8FD"/><stop offset="100%" stop-color="#DCE7F5"/></radialGradient>
            <radialGradient id="pFill" cx="40%" cy="40%" r="80%"><stop offset="0%" stop-color="#EFF8F4"/><stop offset="100%" stop-color="#C9E5DA"/></radialGradient>
          </defs>
          <rect x="0" y="0" width="560" height="340" rx="20" fill="#FBF9F4"/>
          <ellipse cx="285" cy="168" rx="238" ry="132" fill="url(#npFill)" stroke="#3F6FB6" stroke-width="2.5"/>
          <text x="478" y="88" text-anchor="end" font-family="Caladea, Georgia, serif" font-size="34" font-weight="700" fill="#2B4F86">NP</text>
          <text x="478" y="110" text-anchor="end" font-family="Carlito, sans-serif" font-size="12.5" fill="#536B8E">se verifica rápido</text>
          <ellipse cx="206" cy="183" rx="135" ry="82" fill="url(#pFill)" stroke="#0E6B5C" stroke-width="2.5"/>
          <text x="206" y="180" text-anchor="middle" font-family="Caladea, Georgia, serif" font-size="36" font-weight="700" fill="#0B5A4D">P</text>
          <text x="206" y="202" text-anchor="middle" font-family="Carlito, sans-serif" font-size="12.5" fill="#3F6257">se resuelve rápido</text>
          <ellipse cx="430" cy="197" rx="48" ry="42" fill="rgba(222,95,67,.08)" stroke="#DE5F43" stroke-width="1.6" stroke-dasharray="5 5"/>
          {dots}
          <text x="430" y="263" text-anchor="middle" font-family="Carlito, sans-serif" font-size="13" font-weight="700" fill="#9C3621">NP-completos</text>
          <text x="20" y="28" font-family="Carlito, sans-serif" font-size="13" font-weight="700" fill="#647168">MUNDO A · CONJETURA ACTUAL</text>
          <text x="20" y="321" font-family="Carlito, sans-serif" font-size="12.5" fill="#647168">P ⊆ NP. Se cree que la inclusión es estricta, pero todavía nadie lo demostró.</text>
        </svg>
        """
    return """
    <svg viewBox="0 0 560 340" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Diagrama hipotético del mundo P igual a NP">
      <defs>
        <radialGradient id="allFill" cx="45%" cy="38%" r="80%"><stop offset="0%" stop-color="#F3FAF6"/><stop offset="55%" stop-color="#D5EBE2"/><stop offset="100%" stop-color="#DFE9F6"/></radialGradient>
      </defs>
      <rect x="0" y="0" width="560" height="340" rx="20" fill="#FBF9F4"/>
      <text x="20" y="28" font-family="Carlito, sans-serif" font-size="13" font-weight="700" fill="#647168">MUNDO B · HIPÓTESIS ABIERTA</text>
      <ellipse cx="285" cy="174" rx="238" ry="132" fill="url(#allFill)" stroke="#0E6B5C" stroke-width="2.5"/>
      <text x="285" y="158" text-anchor="middle" font-family="Caladea, Georgia, serif" font-size="44" font-weight="700" fill="#0B4C41">P = NP</text>
      <text x="285" y="187" text-anchor="middle" font-family="Carlito, sans-serif" font-size="13.5" fill="#3F6257">Todos los problemas NP tendrían algoritmo polinomial.</text>
      <rect x="181" y="213" width="208" height="34" rx="17" fill="#FBEBCF" stroke="#E7B86A"/>
      <text x="285" y="235" text-anchor="middle" font-family="Carlito, sans-serif" font-size="13.5" font-weight="700" fill="#8A5510">NP-completos ⊆ P</text>
      <text x="20" y="321" font-family="Carlito, sans-serif" font-size="12.5" fill="#647168">Si existiera un algoritmo polinomial para UN solo NP-completo, todo NP caería dentro de P.</text>
    </svg>
    """


def _tab_verifier() -> None:
    left, right = st.columns([0.84, 2.06], gap="large")
    with left:
        n = st.slider("Cantidad de números n", min_value=4, max_value=18, value=10, step=1, key="np_n")
    weights = WEIGHTS[: int(n)]
    labels = [f"w{i + 1}={w}" for i, w in enumerate(weights)]
    hidden_idx = [i for i in range(int(n)) if i % 3 == 0]
    target = sum(weights[i] for i in hidden_idx)
    hidden_labels = [labels[i] for i in hidden_idx]
    option_set = set(labels)
    if "np_cert" in st.session_state:
        cleaned = [x for x in st.session_state["np_cert"] if x in option_set]
        if cleaned != st.session_state["np_cert"]:
            st.session_state["np_cert"] = cleaned
    with left:
        st.markdown(
            f'<div class="mini-card"><div class="label">Instancia de Subset Sum</div>'
            f'<div style="font-family:var(--serif);font-size:1.5rem;font-weight:700;color:#1B2721">objetivo = {target}</div>'
            f'<div class="small-muted" style="margin-top:.25rem">Elegí un subconjunto de los {n} números cuya suma dé exactamente {target}.</div></div>',
            unsafe_allow_html=True,
        )
        st.multiselect("Tu certificado (subconjunto)", options=labels, key="np_cert", placeholder="Elegí algunos números…")
        b1, b2 = st.columns(2, gap="small")
        with b1:
            st.button("Cargar uno válido", key="np_valid", on_click=_load_certificate, args=(hidden_labels,), width="stretch")
        with b2:
            st.button("Limpiar", key="np_clear", on_click=_clear_certificate, width="stretch")
        selected = st.session_state.get("np_cert", [])
        selected_values = [int(x.split("=")[1]) for x in selected]
        selected_sum = sum(selected_values)
        valid = bool(selected) and selected_sum == target
        st.markdown(
            f'<div class="mini-card" style="margin-top:.45rem"><div class="label">Verificador en O(n)</div>'
            f'<div style="font-family:var(--mono);font-size:.82rem;line-height:1.65;color:#1B2721">'
            f'suma = {" + ".join(str(v) for v in selected_values) if selected_values else "0"} = <strong>{selected_sum}</strong><br>'
            f'¿suma == {target}? <strong style="color:{"#0E6B5C" if valid else "#9C3621"}">{"SÍ" if valid else "NO"}</strong></div>'
            f'<div class="small-muted" style="margin-top:.3rem">El verificador solo hace {len(selected_values)} suma(s) y una comparación. No busca: comprueba.</div></div>',
            unsafe_allow_html=True,
        )
    work_subsets = 2 ** int(n)
    with right:
        if not selected:
            ui.callout(
                "tip",
                "Elegí números a la izquierda (o cargá un certificado válido) y mirá cómo el verificador los comprueba al instante. "
                "Después compará ese costo con lo que costaría encontrar la solución sin ayuda.",
                title="Probá el verificador:",
            )
        elif valid:
            ui.callout(
                "ok",
                f"<strong>Certificado válido.</strong> La suma de {len(selected_values)} números da exactamente {target}. "
                f"El verificador trabajó en O(n): {len(selected_values)} suma(s) y una comparación. "
                f"En cambio, encontrar ese subconjunto por fuerza bruta puede requerir revisar hasta 2^{n} = {ui.sp(work_subsets)} subconjuntos.",
                title="¡Aceptado!",
            )
        else:
            diff = selected_sum - target
            hint = f"te pasaste por {diff}" if diff > 0 else f"te faltan {-diff}"
            ui.callout(
                "danger",
                f"<strong>Certificado inválido.</strong> Tu subconjunto suma {selected_sum} y el objetivo es {target}: {hint}. "
                "El verificador lo detecta en tiempo lineal, sin buscar otra combinación: rechaza y termina.",
                title="Rechazado:",
            )

        xs = list(range(2, 19))
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs, y=[2**x for x in xs], mode="lines", name="2ⁿ · subconjuntos (fuerza bruta)", line=dict(color=T.CORAL, width=3)))
        fig.add_trace(go.Scatter(x=xs, y=[x**3 for x in xs], mode="lines", name="n³ · polinomial", line=dict(color=T.AMBER, width=2.4)))
        fig.add_trace(go.Scatter(x=xs, y=[x**2 for x in xs], mode="lines", name="n² · polinomial", line=dict(color=T.BLUE, width=2.4)))
        fig.add_trace(go.Scatter(x=xs, y=[x for x in xs], mode="lines", name="n · verificar el certificado", line=dict(color=T.GREEN, width=3)))
        fig.add_vline(x=int(n), line=dict(color=T.MUTED, width=1.5, dash="dash"))
        fig.add_trace(go.Scatter(x=[n, n, n], y=[2**int(n), int(n) ** 2, int(n)], mode="markers", showlegend=False,
                                 marker=dict(size=9, color=[T.CORAL, T.BLUE, T.GREEN], line=dict(color="#FFFDF8", width=1.5)),
                                 hovertemplate="n = %{x}<br>%{y:,}<extra></extra>"))
        ui.base_layout(fig, height=360, x_title="tamaño de la instancia n", y_title="operaciones (escala log)", y_log=True)
        fig.update_xaxes(dtick=2)
        fig.update_yaxes(dtick=1)
        ui.plot(fig, key="plot_np_growth")
        ratio = work_subsets / int(n)
        ui.callout(
            "insight",
            f"Con n = {n}, verificar cuesta a lo sumo <strong>{n} sumas</strong>; revisar todos los subconjuntos cuesta hasta "
            f"<strong>{ui.sp(work_subsets)}</strong> comprobaciones, unas <strong>{ui.sp(ratio, 0)} veces más</strong>. "
            "Esa asimetría entre verificar y encontrar es justamente lo que define a NP. Si mañana alguien encontrara un algoritmo polinomial "
            "para Subset Sum (o para cualquier NP-completo), entonces P = NP.",
            title="La asimetría que define NP:",
        )
    ui.stat_row(
        [
            {"k": "n", "v": str(n), "small": True, "accent": "blue"},
            {"k": "Objetivo", "v": str(target), "small": True, "accent": "amber"},
            {"k": "Suma de tu certificado", "v": str(selected_sum), "small": True},
            {"k": "Subconjuntos posibles", "v": ui.sp(work_subsets), "small": True, "accent": "coral", "s": "2ⁿ"},
            {"k": "Trabajo del verificador", "v": f"{len(selected_values)} sumas", "small": True, "accent": "green", "s": "O(n)"},
        ]
    )
    ui.callout(
        "tip",
        "El problema de decisión es: «¿existe un subconjunto que sume exactamente T?». Un <strong>certificado</strong> es el subconjunto propuesto. "
        "El <strong>verificador</strong> comprueba en tiempo polinomial que la suma sea T. Subset Sum está en NP; además es NP-completo (y débilmente NP-completo, "
        "porque tiene un algoritmo pseudopolinomial O(n·T)).",
        title="Por qué Subset Sum es NP:",
    )


def _tab_worlds() -> None:
    world = st.radio(
        "Escenario",
        ["A", "B"],
        format_func=lambda w: "Mundo A · P ≠ NP (lo que se cree hoy)" if w == "A" else "Mundo B · P = NP (hipotético)",
        horizontal=True, key="np_world",
    )
    st.markdown(f'<div class="world-card">{_world_svg(world)}</div>', unsafe_allow_html=True)
    if world == "A":
        ui.callout(
            "insight",
            "Es el escenario que la comunidad científica considera más probable, pero <strong>no está demostrado</strong>. "
            "Implica que existen problemas NP-completos que no se pueden resolver en tiempo polinomial en el peor caso. "
            "No significa que no se puedan resolver: se resuelven con algoritmos exponenciales, con restricciones, con aproximaciones o con suerte.",
            title="Si P ≠ NP (conjetura):",
        )
        ui.mini_cards(
            [
                ("Consecuencia 1", "Límites reales", "SAT, 3-SAT, clique, ciclo hamiltoniano, mochila 0/1 (decisión) y TSP no tendrían algoritmo polinomial. Para instancias grandes, exactitud y eficiencia no se pueden tener ambas."),
                ("Consecuencia 2", "Criptografía plausible", "La seguridad de RSA se apoya en que factorizar números grandes es difícil. Si P ≠ NP, sigue siendo plausible que ciertos problemas unidireccionales sean intratables."),
                ("Consecuencia 3", "Diseño con concesiones", "Atacás el problema con restricciones (árboles, grafos pequeños), aproximación con ratio, parámetros fijos (FPT), branch & bound o heurísticas."),
            ],
            cols=3,
        )
    else:
        ui.callout(
            "warn",
            "Este mundo es <strong>hipotético</strong>: hoy nadie sabe si P = NP. Si fuera cierto, existiría un algoritmo polinomial para SAT y, "
            "como todo problema NP se reduce a SAT en tiempo polinomial, todos los problemas NP serían tratables en tiempo polinomial.",
            title="Si P = NP (hipótesis abierta):",
        )
        ui.mini_cards(
            [
                ("Consecuencia 1", "Optimización sin drama", "Planificación, rutas, horarios, mochila y satisfacibilidad se resolverían en tiempo polinomial. Sería un cambio radical en logística, IA y verificación."),
                ("Consecuencia 2", "Criptografía en jaque", "RSA, Diffie-Hellman y esquemas basados en factorización o logaritmo discreto dejarían de ser seguros en su forma actual: habría ataques polinomiales teóricos."),
                ("Consecuencia 3", "Matemática asistida", "Encontrar demostraciones formales de teoremas sería tratable: buscar la prueba y verificarla son problemas NP. La verificación ya es polinomial."),
            ],
            cols=3,
        )
    ui.callout(
        "insight",
        "Lo único que separa al Mundo A del Mundo B es <strong>un solo algoritmo polinomial para un solo problema NP-completo</strong>. "
        "Por eso las reducciones son tan poderosas: no hace falta atacar cada problema por separado.",
        title="El detalle clave:",
    )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "Diseñar algoritmos también es reconocer cuándo un problema se resiste. "
        "<strong>P</strong> son los problemas que se resuelven en tiempo polinomial; <strong>NP</strong> los que se pueden verificar en tiempo polinomial "
        "dado un certificado. La gran pregunta abierta es si <strong>P = NP</strong>. Mientras tanto, saber que un problema es NP-completo te dice qué estrategias tienen sentido."
    )

    ui.section_head("Mapa conceptual", "Las clases que tenés que distinguir", tight=True)
    ui.mini_cards(
        [
            ("Clase P", "Se resuelve rápido", "Problemas de decisión que admiten un algoritmo que corre en tiempo polinomial en el tamaño de la entrada. Ejemplos: ordenar, buscar, camino más corto, árbol de expansión mínimo."),
            ("Clase NP", "Se verifica rápido", "Problemas cuya solución, si te la dan (certificado), se puede comprobar en tiempo polinomial. P ⊆ NP, porque si podés resolverlo, podés verificar la respuesta."),
            ("NP-completo", "En la frontera de NP", "Está en NP y es NP-duro: todo problema NP se reduce a él en tiempo polinomial. Si UNO tuviera algoritmo polinomial, P = NP. Ejemplos: SAT, 3-SAT, clique, ciclo hamiltoniano."),
            ("NP-duro", "Al menos tan difícil como NP", "Todo problema NP se reduce a él, pero no hace falta que él mismo esté en NP (puede no ser un problema de decisión). Ejemplo: el problema de optimización del viajante."),
        ],
        cols=4,
    )
    row = st.columns(2, gap="medium")
    with row[0]:
        ui.formula_card(
            "P, NP y la conjetura central",
            r"\begin{gathered}"
            r"P \subseteq NP \qquad \text{¿}P = NP\text{? (abierto)} \\[3pt]"
            r"L \in NP \iff \exists V\ \text{polinomial}: \\[2pt]"
            r"L=\{x:\exists y,\ |y|\le \mathrm{poly}(|x|),\ V(x,y)=1\}"
            r"\end{gathered}",
            "En un problema de decisión la respuesta es sí/no. Un certificado y es una solución candidata de tamaño polinomial; V la verifica en tiempo polinomial.",
        )
    with row[1]:
        ui.formula_card(
            "Reducciones y completitud",
            r"\begin{gathered}"
            r"A \le_p B \;\Longrightarrow\; (B \in P \Rightarrow A \in P) \\[3pt]"
            r"B \text{ es NP-completo} \iff B\in NP \ \wedge\ B \text{ es NP-duro}"
            r"\end{gathered}",
            "Una reducción polinomial transforma instancias de A en instancias de B conservando la respuesta sí/no. Para probar que B es NP-completo: mostrar B ∈ NP y reducir un NP-completo conocido A a B.",
        )
    ui.show_table(
        ["Problema NP-completo", "Pregunta de decisión", "Certificado que se verifica en tiempo polinomial"],
        [
            ["<strong>SAT</strong>", "¿Hay una asignación de verdad que satisfaga una fórmula booleana?", "La asignación de verdad (una por variable); se evalúa la fórmula."],
            ["<strong>3-SAT</strong>", "¿Se satisface una fórmula CNF con cláusulas de exactamente 3 literales?", "La asignación de verdad; se revisan las cláusulas."],
            ["<strong>Clique</strong>", "¿Tiene el grafo un clique de tamaño k?", "El conjunto de k vértices; se revisan sus k(k−1)/2 aristas."],
            ["<strong>Ciclo hamiltoniano</strong>", "¿Hay un ciclo que visite cada vértice exactamente una vez?", "El orden de los vértices del ciclo; se revisan las n aristas."],
            ["<strong>Subset Sum</strong>", "¿Hay un subconjunto de números que sume exactamente T?", "El subconjunto; se suma y se compara con T."],
            ["<strong>Mochila 0/1 (decisión)</strong>", "¿Hay una selección de valor ≥ V con peso ≤ W?", "La selección de ítems; se suman peso y valor."],
        ],
    )
    ui.callout(
        "tip",
        "Cómo probar que un problema B es NP-completo: <strong>(1)</strong> demostrá que B ∈ NP exhibiendo un certificado y un verificador polinomial; "
        "<strong>(2)</strong> elegí un problema A ya conocido como NP-completo y construí una reducción A ≤p B; "
        "<strong>(3)</strong> probá que la reducción va y vuelve en tiempo polinomial y que conserva la respuesta sí/no. "
        "Clásicos para reducir: 3-SAT, Clique, Vertex Cover, Ciclo Hamiltoniano.",
        title="Receta para una demostración:",
    )

    ui.section_head("Simulaciones", "Verificar es fácil; encontrar es otra historia", "Dos pestañas para tocar la asimetría entre verificar y buscar, y para explorar los dos mundos posibles.")
    active = ui.sim_tabs(["Verificador vs búsqueda", "P vs NP: dos mundos"], "sim_complejidad")
    if active == 0:
        _tab_verifier()
    else:
        _tab_worlds()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "complejidad_1",
            "¿Qué significa que un problema de decisión B sea NP-completo?",
            [
                "Que no tiene ningún algoritmo que lo resuelva, ni siquiera en tiempo exponencial.",
                "Que se puede verificar rápido y que todo problema NP se reduce a B en tiempo polinomial.",
                "Que siempre requiere al menos 2ⁿ pasos, sin importar el algoritmo.",
                "Que solo puede resolverse con backtracking.",
            ],
            1,
            "NP-completo significa B ∈ NP (hay un verificador polinomial para un certificado) y B es NP-duro (todo problema NP se reduce a B en tiempo polinomial). Si B tuviera un algoritmo polinomial, entonces P = NP.",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
