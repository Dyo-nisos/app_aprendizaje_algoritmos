"""AlgoLab: visual, hands-on algorithm design lab (Streamlit entry point)."""

from __future__ import annotations

import importlib
import time

import streamlit as st

from core import ui
from core.content import NAV_GROUPS, TOPICS

st.set_page_config(
    page_title="AlgoLab · Diseño de algoritmos",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="auto",
    menu_items={
        "Get Help": "https://grado.pol.una.py/course/view.php?id=8187",
        "About": "AlgoLab: laboratorio visual de diseño de algoritmos. Hecho con Python, Streamlit y Plotly.",
    },
)

ui.inject_css()

# Session defaults
if "nav" not in st.session_state:
    st.session_state["nav"] = "inicio"
if "visited" not in st.session_state:
    st.session_state["visited"] = []
if "quiz_results" not in st.session_state:
    st.session_state["quiz_results"] = {}

current = st.session_state["nav"]
topic_ids = {t["id"] for t in TOPICS}
if current in topic_ids:
    if st.session_state.pop("_reset_skip_mark", False):
        # Do not re-mark the current topic on the same rerun that resets progress.
        visited_now = set(st.session_state.get("visited", []))
        visited_now.discard(current)
        st.session_state["visited"] = sorted(visited_now)
    else:
        ui.mark_visited(current)

# Scroll back to the top only when a navigation action changed the section.
if st.session_state.pop("_scroll_top", False):
    nav_js = """
        <script>
          // nav nonce __NONCE__
          (function () {
            function toTop() {
              try {
                var doc = window.parent.document;
                var main = doc.querySelector('main');
                if (main) { main.scrollTop = 0; }
                doc.documentElement.scrollTop = 0;
                if (doc.body) { doc.body.scrollTop = 0; }
                if (window.parent.innerWidth < 820) {
                  var collapse = doc.querySelector('[data-testid="stSidebarCollapseButton"] button');
                  if (collapse) { collapse.click(); }
                }
              } catch (e) {}
            }
            toTop();
            setTimeout(toTop, 60);
            setTimeout(toTop, 220);
            setTimeout(toTop, 480);
          })();
        </script>
        """.replace("__NONCE__", str(time.time_ns()))
    st.iframe(nav_js, height=1, width=1)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            """
            <div class="side-brand">
              <div class="side-logo">AlgoLab<span class="dot"></span></div>
              <div class="side-tag">Laboratorio visual de algoritmos</div>
              <div class="side-course">
                <div class="label">Curso base</div>
                <div class="name">Algoritmos y Estructura de Datos III</div>
                <div class="meta">FP-UNA · Aula 8187 · 2026_2</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for group, items in NAV_GROUPS:
            if group:
                st.markdown(f'<div class="side-group">{group}</div>', unsafe_allow_html=True)
            for nav_id, label in items:
                st.button(
                    label,
                    key=f"nav_{nav_id}",
                    on_click=ui.set_nav,
                    args=(nav_id,),
                    type="primary" if current == nav_id else "secondary",
                    width="stretch",
                )
        visited = ui.get_visited()
        explored = len(visited & topic_ids)
        total = len(TOPICS)
        width = int(round(100 * explored / total)) if total else 0
        st.markdown(
            f"""
            <div class="side-progress">
              <div class="row"><span class="title">Tu recorrido</span><span class="count">{explored} / {total}</span></div>
              <div class="track"><div class="fill" style="width:{width}%"></div></div>
              <div class="hint">Los temas se marcan como explorados cuando los abrís. El progreso vive en esta sesión.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Reiniciar recorrido",
            key="reset_progress",
            on_click=ui.reset_progress,
            type="tertiary",
            width="stretch",
        )


render_sidebar()

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

if current == "inicio":
    from views import home as view
elif current == "biblioteca":
    from views import biblioteca as view
else:
    try:
        view = importlib.import_module(f"views.{current}")
    except ModuleNotFoundError:
        view = None

if view is not None:
    view.render()
else:
    # Temporary friendly placeholder for sections still being built.
    topic = next((t for t in TOPICS if t["id"] == current), None)
    if topic:
        ui.topic_header(topic)
        ui.callout("tip", "Este tema está en preparación.")
    else:
        st.session_state["nav"] = "inicio"
        st.rerun()
