"""Landing page: hero, learning path and course map."""

from __future__ import annotations

import math

import streamlit as st

from core import ui
from core.content import COURSE_URL, TOPICS

TOTAL_SIMS = sum(len(t["sims"]) for t in TOPICS)


def _hero_svg() -> str:
    """Small growth-race chart drawn from real functions for n = 1..30."""
    max_n = 30
    x0, x1 = 44.0, 430.0
    y0, y_top = 268.0, 64.0
    y_max = float(max_n**2)

    def pts(fn):
        out = []
        for n in range(1, max_n + 1):
            x = x0 + (x1 - x0) * (n - 1) / (max_n - 1)
            y = y0 - (y0 - y_top) * (fn(n) / y_max)
            out.append((x, y))
        return " ".join(f"{x:.2f},{y:.2f}" for x, y in out)

    def dot(fn, n):
        x = x0 + (x1 - x0) * (n - 1) / (max_n - 1)
        y = y0 - (y0 - y_top) * (fn(n) / y_max)
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.2" fill="#FFFDF7" stroke="none"/>'

    f_n2 = lambda n: n * n
    f_nlog = lambda n: n * math.log2(n)
    f_n = lambda n: n
    grid = []
    for frac in (0.25, 0.5, 0.75, 1.0):
        gy = y0 - (y0 - y_top) * frac
        grid.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x1}" y2="{gy:.1f}" stroke="rgba(255,255,255,.10)" stroke-width="1" stroke-dasharray="4 6"/>')
    ticks = []
    for n in (1, 10, 20, 30):
        tx = x0 + (x1 - x0) * (n - 1) / (max_n - 1)
        ticks.append(f'<text x="{tx:.1f}" y="292" text-anchor="middle" fill="rgba(255,253,247,.5)" font-size="11" font-family="Carlito, sans-serif">{n}</text>')
    dots = "".join(dot(fn, n) for fn in (f_n2, f_nlog, f_n) for n in (10, 20, 30))
    return f"""
    <svg viewBox="0 0 470 332" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Carrera de crecimiento entre n al cuadrado, n log n y n">
      <defs>
        <linearGradient id="heroGlow" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="rgba(255,255,255,.10)"/>
          <stop offset="100%" stop-color="rgba(255,255,255,.035)"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="468" height="330" rx="24" fill="url(#heroGlow)" stroke="rgba(255,255,255,.14)"/>
      <text x="24" y="34" fill="#FFFDF7" font-size="17" font-weight="700" font-family="Caladea, Georgia, serif">Carrera de crecimiento</text>
      <text x="446" y="34" text-anchor="end" fill="rgba(255,253,247,.5)" font-size="11.5" font-family="Carlito, sans-serif">n = 1 … 30</text>
      {''.join(grid)}
      <line x1="{x0}" y1="{y0}" x2="{x1 + 8}" y2="{y0}" stroke="rgba(255,255,255,.25)" stroke-width="1.5"/>
      <polyline points="{pts(f_n2)}" fill="none" stroke="#F4B454" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
      <polyline points="{pts(f_nlog)}" fill="none" stroke="#7ED9C4" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      <polyline points="{pts(f_n)}" fill="none" stroke="#8FB8FF" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      {dots}
      <text x="438" y="58" text-anchor="end" fill="#F4B454" font-size="13" font-weight="700" font-family="DejaVu Sans Mono, monospace">n² = 900</text>
      <text x="438" y="226" text-anchor="end" fill="#7ED9C4" font-size="12.5" font-weight="700" font-family="DejaVu Sans Mono, monospace">n log₂ n ≈ 147</text>
      <text x="438" y="252" text-anchor="end" fill="#8FB8FF" font-size="12.5" font-weight="700" font-family="DejaVu Sans Mono, monospace">n = 30</text>
      {''.join(ticks)}
      <text x="24" y="316" fill="rgba(255,253,247,.48)" font-size="11.5" font-family="Carlito, sans-serif">Mismo n, distinto costo. La notación asintótica ignora las constantes y mira la forma.</text>
    </svg>
    """


def _topic_card(topic: dict, visited: set[str]) -> None:
    is_visited = topic["id"] in visited
    status = "Explorado" if is_visited else "Para explorar"
    status_cls = "topic-status done" if is_visited else "topic-status"
    sims = "".join(f'<span class="sim-chip">{ui.esc(s)}</span>' for s in topic["sims"])
    tags = " · ".join(topic["tags"])
    html = f"""
    <div class="topic-card">
      <div class="topic-card-top">
        <span class="topic-num">{topic["num"]}</span>
        <span class="{status_cls}">{status}</span>
      </div>
      <div class="topic-card-kicker">{ui.esc(topic["kicker"])}</div>
      <h3>{ui.esc(topic["title"])}</h3>
      <p>{ui.esc(topic["description"])}</p>
      <div class="topic-sims">{sims}</div>
      <div class="topic-meta">
        <span><strong>{topic["minutes"]} min</strong></span>
        <span>{ui.esc(tags)}</span>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
    st.button(
        "Abrir tema  →",
        key=f"open_{topic['id']}",
        on_click=ui.set_nav,
        args=(topic["id"],),
        width="stretch",
    )


def render() -> None:
    visited = ui.get_visited()
    quiz = ui.get_quiz_results()

    # ------------------------------------------------------------------ Hero
    with st.container(key="hero"):
        left, right = st.columns([1.55, 1], vertical_alignment="center", gap="large")
        with left:
            st.markdown(
                """
                <div class="hero-kicker"><span class="pulse"></span>Algoritmos y Estructura de Datos III · FP-UNA</div>
                <div class="hero-title">Diseño de algoritmos,<br><em>para tocar y ver.</em></div>
                <div class="hero-lead">Un laboratorio visual para entender por qué un algoritmo es mejor que otro.
                Manipulá los datos, mirá las consecuencias en tiempo real y llevate las fórmulas que importan.</div>
                <div class="hero-chips">
                  <span class="hero-chip">8 temas</span>
                  <span class="hero-chip">23 simulaciones</span>
                  <span class="hero-chip">12 libros de referencia</span>
                  <span class="hero-chip">100 % Python</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns([1.35, 1.05])
            with c1:
                st.button(
                    "Empezar por Notación asintótica",
                    key="hero_start",
                    on_click=ui.set_nav,
                    args=("asintotica",),
                    type="primary",
                    width="stretch",
                )
            with c2:
                st.button(
                    "Ver biblioteca",
                    key="hero_library",
                    on_click=ui.set_nav,
                    args=("biblioteca",),
                    width="stretch",
                )
        with right:
            st.markdown(f'<div class="hero-art">{_hero_svg()}</div>', unsafe_allow_html=True)

    # -------------------------------------------------------- How it works
    ui.section_head(
        "Cómo se aprende acá",
        "Tres movimientos en cada tema",
        "La idea no es memorizar pseudocódigo: es construir intuición, romperla y volver a armarla con evidencia.",
    )
    st.markdown(
        """
        <div class="steps-grid">
          <div class="step-card">
            <div class="step-n">01</div>
            <h4>Explorá</h4>
            <p>Una explicación breve, las fórmulas fundamentales y una tabla comparativa para ubicarte antes de tocar nada.</p>
          </div>
          <div class="step-card">
            <div class="step-n">02</div>
            <h4>Manipulá</h4>
            <p>Cambiá coeficientes, arreglos, grafos, patrones o capacidades. Cada control actualiza el gráfico y los números al instante.</p>
          </div>
          <div class="step-card">
            <div class="step-n">03</div>
            <h4>Comprobá</h4>
            <p>Un chequeo rápido y fuentes reales por tema. Si algo no cierra, volvé a la simulación y probá un caso borde.</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------- Path
    ui.section_head(
        "Ruta de aprendizaje",
        "Ocho temas, de la cota al límite",
        "El recorrido sigue la lógica del curso: primero medir, después ordenar y buscar, luego estructurar, recorrer grafos, diseñar y finalmente reconocer los problemas que se resisten.",
    )
    if visited:
        explored = len(visited & {t["id"] for t in TOPICS})
        correct = sum(1 for k, v in quiz.items() if v)
        check_word = "chequeo correcto" if correct == 1 else "chequeos correctos"
        ui.callout(
            "tip",
            f"Llevás <strong>{explored} de {len(TOPICS)} temas explorados</strong> y <strong>{correct} {check_word}</strong>. "
            "Podés retomar por cualquier tema; no hay orden obligatorio.",
            title="Tu progreso",
        )
    for row_start in range(0, len(TOPICS), 2):
        cols = st.columns(2, gap="medium")
        for topic, col in zip(TOPICS[row_start:row_start + 2], cols):
            with col:
                with st.container(border=True, key=f"topic-card-{topic['id']}"):
                    _topic_card(topic, visited)

    # ------------------------------------------------------- Books preview
    ui.section_head(
        "La biblioteca detrás",
        "Libros que acompañan cada simulación",
        "No hace falta tenerlos todos: elegí uno de cabecera y usá los demás como consulta cuando un tema se ponga difícil.",
    )
    ui.mini_cards(
        [
            ("Referencia completa", "CLRS · Introduction to Algorithms", "El manual del curso. Análisis, ordenación, grafos, DP y NP con rigor y ejemplos."),
            ("Diseño con intuición", "Kleinberg & Tardos · Algorithm Design", "Explica cómo se piensa un algoritmo y por qué una técnica voraz o de DP es correcta."),
            ("Visual y práctico", "Sedgewick & Wayne · Algorithms", "La mejor compañía para ordenación, búsqueda y grafos con visualizaciones y código real."),
        ],
        cols=3,
    )
    st.button(
        "Ver los 12 libros y recursos abiertos  →",
        key="home_library_big",
        on_click=ui.set_nav,
        args=("biblioteca",),
        type="primary",
    )

    # ------------------------------------------------------- Transparency
    ui.section_head(
        "Cómo se armó este recorrido",
        "Sobre el curso y las fuentes",
    )
    st.markdown(
        f"""
        <div class="home-footer">
          <strong>Curso de referencia:</strong> Algoritmos y Estructura de Datos III (FP-UNA, aula virtual 8187, 2026_2).
          El aula virtual es privada y requiere inicio de sesión, así que la app se organizó a partir de su
          <strong>descripción pública</strong> y del programa estándar de la cátedra: análisis del costo computacional,
          búsqueda y ordenación interna y externa, búsqueda de texto, algoritmos de grafos y técnicas de diseño.
          Cada tema cita libros y recursos abiertos para ampliar; las simulaciones y el código son propios y están hechos en Python
          (Streamlit + Plotly).<br><br>
          <a href="{COURSE_URL}" target="_blank" rel="noopener noreferrer">Abrir el aula virtual del curso ↗</a>
        </div>
        """,
        unsafe_allow_html=True,
    )
