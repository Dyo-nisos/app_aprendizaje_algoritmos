"""Library: books, open resources and a suggested study plan."""

from __future__ import annotations

import streamlit as st

from core import ui
from core.content import BOOKS, COURSE_CONTEXT, COURSE_NAME, COURSE_URL, OPEN_RESOURCES


def _book_card(book: dict) -> str:
    return f"""
    <div class="book-card">
      <div class="book-cover" style="background:{book['color']}">
        <div class="bc-short">{ui.esc(book['short'])}</div>
        <div class="bc-year">AlgoLab</div>
      </div>
      <div class="book-info">
        <div class="b-level">{ui.esc(book['level'])}</div>
        <h4>{ui.esc(book['title'])}</h4>
        <div class="b-authors">{ui.esc(book['authors'])}</div>
        <div class="b-edition">{ui.esc(book['edition'])} · {ui.esc(book['publisher'])}</div>
        <p>{ui.esc(book['why'])}</p>
        <div class="b-chapters"><strong>Dónde mirar:</strong> {ui.esc(book['chapters'])}</div>
        <a href="{ui.esc(book['url'])}" target="_blank" rel="noopener noreferrer">Ver libro / referencia ↗</a>
      </div>
    </div>
    """


def render() -> None:
    st.markdown(
        """
        <div class="topic-head" data-num="B" style="--accent:#7557A6">
          <div class="inner">
            <div class="topline"><span class="kicker">Biblioteca y fuentes</span></div>
            <h1>Para seguir leyendo</h1>
            <p class="lead">Doce libros que cubren el curso de punta a punta, ocho recursos abiertos para practicar y un plan de estudio sugerido.</p>
            <div class="chips">
              <span class="chip accent">12 libros</span>
              <span class="chip">8 recursos abiertos</span>
              <span class="chip">Plan de 8 semanas</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    ui.callout(
        "insight",
        f"El aula virtual del curso (<strong>{COURSE_NAME}</strong>, {COURSE_CONTEXT}) es privada y redirige al login. "
        f"Por eso la app se basa en su <strong>descripción pública</strong> y en el programa estándar de la cátedra. "
        f"Podés abrir el curso original desde <a href='{COURSE_URL}' target='_blank' rel='noopener noreferrer'>grado.pol.una.py</a> con tu cuenta.",
        title="Punto de partida",
    )

    ui.section_head(
        "Libros recomendados",
        "Elegí un libro de cabecera y dos de consulta",
        "CLRS suele ser el texto base. Si una explicación se vuelve cuesta arriba, probá la misma idea en Kleinberg & Tardos, DPV o Grokking Algorithms y volvé al formalismo después.",
    )
    for start in range(0, len(BOOKS), 2):
        cols = st.columns(2, gap="medium")
        for book, col in zip(BOOKS[start:start + 2], cols):
            with col:
                st.markdown(_book_card(book), unsafe_allow_html=True)

    ui.section_head(
        "Recursos abiertos",
        "Para practicar y contrastar",
        "Visualizadores, cursos y referencias gratuitas. Se abren en una pestaña nueva.",
    )
    for start in range(0, len(OPEN_RESOURCES), 2):
        cols = st.columns(2, gap="medium")
        for res, col in zip(OPEN_RESOURCES[start:start + 2], cols):
            with col:
                st.markdown(
                    f"""
                    <div class="source-item" style="align-items:flex-start">
                      <div>
                        <div class="s-title">{ui.esc(res['name'])} <span class="tag violet">{ui.esc(res['kind'])}</span></div>
                        <div class="s-why">{ui.esc(res['why'])}</div>
                        <div style="margin-top:.45rem"><a href="{ui.esc(res['url'])}" target="_blank" rel="noopener noreferrer" style="color:#0E6B5C;font-weight:700;font-size:.83rem;text-decoration:none">Abrir recurso ↗</a></div>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    ui.section_head(
        "Plan de estudio sugerido",
        "Ocho semanas para recorrer la app",
        "Es una sugerencia flexible: si ya manejás un tema, saltealo y usá el tiempo para los ejercicios.",
    )
    rows = [
        ["1", "Notación asintótica y recurrencias", "Resolver 5 ejercicios de testigos (c, n₀) y clasificar pares de funciones."],
        ["2", "Teorema Maestro y divide y vencerás", "Deducir la recurrencia de merge sort, búsqueda binaria y Strassen."],
        ["3", "Ordenación interna", "Comparar merge, quick y heap en datos ordenados, invertidos y aleatorios."],
        ["4", "Hashing, B-árboles y ordenación externa", "Calcular pasadas y E/S para N = 100.000 con distintos tamaños de buffer."],
        ["5", "Búsqueda de texto", "Implementar KMP desde cero y verificar la tabla π con varios patrones."],
        ["6", "Grafos", "Implementar BFS, DFS, Dijkstra y Kruskal; probar con un grafo propio."],
        ["7", "Técnicas de diseño", "Reconocer cuándo conviene DP, voraz o backtracking en 10 enunciados."],
        ["8", "Complejidad y repaso", "Explicar P, NP y NP-completo con tus palabras y rendir un parcial simulado."],
    ]
    ui.show_table(["Semana", "Foco", "Entregable sugerido"], rows, numeric_cols=[0])

    ui.callout(
        "tip",
        "Las referencias por tema están al final de cada sección. Si un link externo cambia, buscá el título exacto del libro o el nombre del recurso: son obras conocidas y fáciles de ubicar.",
        title="Sobre los enlaces",
    )
