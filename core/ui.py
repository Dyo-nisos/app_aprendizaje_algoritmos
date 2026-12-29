"""Shared Streamlit UI helpers."""

from __future__ import annotations

import html
import math
from pathlib import Path
from typing import Iterable, Sequence

import plotly.graph_objects as go
import streamlit as st

from core import theme as T
from core.content import TOPIC_BY_ID, TOPIC_RESOURCES, TOPICS

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Navigation and progress
# ---------------------------------------------------------------------------

def set_nav(target: str) -> None:
    st.session_state["nav"] = target
    st.session_state["_scroll_top"] = True


def reset_progress() -> None:
    st.session_state["visited"] = []
    st.session_state["quiz_results"] = {}
    st.session_state["_reset_skip_mark"] = True
    for key in list(st.session_state.keys()):
        if key.startswith("quiz_res_") or key.startswith("quiz_ans_"):
            st.session_state.pop(key, None)


def mark_visited(topic_id: str) -> None:
    if topic_id not in TOPIC_BY_ID:
        return
    visited = set(st.session_state.get("visited", []))
    visited.add(topic_id)
    st.session_state["visited"] = sorted(visited)


def get_visited() -> set[str]:
    return set(st.session_state.get("visited", []))


def get_quiz_results() -> dict[str, bool]:
    return dict(st.session_state.get("quiz_results", {}))


def record_quiz(quiz_id: str, correct: bool) -> None:
    results = get_quiz_results()
    results[quiz_id] = bool(correct)
    st.session_state["quiz_results"] = results
    topic_id = quiz_id.split("_", 1)[0]
    if correct and topic_id in TOPIC_BY_ID:
        mark_visited(topic_id)


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def sp(value: float | int, decimals: int = 0) -> str:
    """Spanish number formatting: dot for thousands, comma for decimals."""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return f"{value:,}".replace(",", ".")
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "∞" if value > 0 else "-∞"
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sci(value: float, decimals: int = 2) -> str:
    if value == 0:
        return "0"
    if math.isinf(value):
        return "∞" if value > 0 else "-∞"
    exp = int(math.floor(math.log10(abs(value))))
    mant = value / (10 ** exp)
    mant_str = f"{mant:.{decimals}f}".replace(".", ",")
    if round(mant, decimals) >= 10:
        mant /= 10
        exp += 1
        mant_str = f"{mant:.{decimals}f}".replace(".", ",")
    return f"{mant_str} × 10{str(exp).translate(_SUP)}"


def big(value: float | int, decimals: int = 2) -> str:
    """Human formatting for potentially huge numbers."""
    if isinstance(value, int) and abs(value) < 10**12:
        return sp(value)
    if isinstance(value, int):
        return sci(float(value), decimals)
    if abs(value) < 10**9:
        return sp(value, decimals if abs(value) < 1000 else 1) if abs(value) != int(abs(value)) else sp(int(value))
    return sci(value, decimals)


def pct(value: float, decimals: int = 0) -> str:
    return f"{sp(value * 100, decimals)} %"


# ---------------------------------------------------------------------------
# CSS and Plotly defaults
# ---------------------------------------------------------------------------

def inject_css() -> None:
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def base_layout(
    fig: go.Figure,
    *,
    height: int = 410,
    x_title: str | None = None,
    y_title: str | None = None,
    showlegend: bool = True,
    x_log: bool = False,
    y_log: bool = False,
    margin: dict | None = None,
    hovermode: str = "closest",
) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=T.FONT_SANS, size=14, color=T.INK),
        margin=margin or dict(l=68, r=22, t=40 if showlegend else 24, b=54),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=12.5),
            itemsizing="constant",
        ),
        hoverlabel=dict(
            bgcolor=T.GREEN_DARK,
            font=dict(color="#FFFDF7", family=T.FONT_SANS, size=13),
            bordercolor=T.GREEN_DARK,
        ),
        hovermode=hovermode,
        showlegend=showlegend,
        xaxis=dict(
            title=dict(text=x_title or "", font=dict(size=13, color=T.MUTED)),
            showgrid=False,
            zeroline=False,
            linecolor=T.BORDER,
            tickcolor=T.BORDER,
            tickfont=dict(size=12, color=T.MUTED),
            **({"type": "log"} if x_log else {}),
        ),
        yaxis=dict(
            title=dict(text=y_title or "", font=dict(size=13, color=T.MUTED)),
            showgrid=True,
            gridcolor=T.GRID,
            zeroline=False,
            linecolor=T.BORDER,
            tickfont=dict(size=12, color=T.MUTED),
            **({"type": "log"} if y_log else {}),
        ),
    )
    if x_log:
        fig.update_xaxes(dtick=None)
    return fig


def plot(fig: go.Figure, key: str | None = None) -> None:
    st.plotly_chart(
        fig,
        width="stretch",
        theme=None,
        config=T.PLOTLY_CONFIG,
        key=key,
    )


# ---------------------------------------------------------------------------
# HTML blocks
# ---------------------------------------------------------------------------

def section_head(eyebrow: str, title: str, subtitle: str = "", *, tight: bool = False) -> None:
    cls = "section-head tight" if tight else "section-head"
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f'<div class="{cls}"><div class="eyebrow">{eyebrow}</div>'
        f"<h2>{title}</h2>{sub}</div>",
        unsafe_allow_html=True,
    )


def topic_header(topic: dict, *, index: int | None = None) -> None:
    accent = T.TOPIC_ACCENTS.get(topic["id"], T.GREEN)
    total = len(TOPICS)
    num = index if index is not None else int(topic["num"])
    chips = [
        f'<span class="chip accent">{topic["hero_stat"]}</span>',
        f'<span class="chip">{topic["minutes"]} min de recorrido</span>',
        f'<span class="chip">Tema {num:02d} de {total:02d}</span>',
    ]
    st.markdown(
        f"""
        <div class="topic-head" data-num="{topic['num']}" style="--accent:{accent}">
          <div class="inner">
            <div class="topline">
              <span class="kicker">{esc(topic['kicker'])}</span>
            </div>
            <h1>{esc(topic['title'])}</h1>
            <p class="lead">{esc(topic['lead'])}</p>
            <div class="chips">{''.join(chips)}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def tldr(markup: str, label: str = "En 30 segundos") -> None:
    st.markdown(
        f'<div class="tldr"><div class="label">{esc(label)}</div>'
        f'<div class="big">{markup}</div></div>',
        unsafe_allow_html=True,
    )


def callout(kind: str, markup: str, *, title: str | None = None) -> None:
    icons = {"tip": "→", "warn": "!", "danger": "×", "insight": "i", "ok": "✓"}
    icon = icons.get(kind, "i")
    title_html = f"<strong>{title}</strong> " if title else ""
    st.markdown(
        f'<div class="callout {kind}"><div class="icon">{icon}</div>'
        f"<div><p>{title_html}{markup}</p></div></div>",
        unsafe_allow_html=True,
    )


def formula_card(label: str, latex: str, note: str = "") -> None:
    with st.container(border=True):
        st.markdown(f'<div class="formula-label">{label}</div>', unsafe_allow_html=True)
        st.latex(latex)
        if note:
            st.markdown(f'<div class="formula-note">{note}</div>', unsafe_allow_html=True)


def stat_row(items: Sequence[dict]) -> None:
    cells = []
    for item in items:
        accent = item.get("accent", "")
        accent_cls = f" accent-{accent}" if accent else ""
        cls = item.get("cls", "")
        size = " small" if item.get("small") else ""
        sub = f'<div class="s">{item["s"]}</div>' if item.get("s") else ""
        cells.append(
            f'<div class="stat{accent_cls}"><div class="k">{item["k"]}</div>'
            f'<div class="v{size} {cls}">{item["v"]}</div>{sub}</div>'
        )
    st.markdown(f'<div class="stat-row">{"".join(cells)}</div>', unsafe_allow_html=True)


def mini_cards(cards: Sequence[tuple[str, str, str]], cols: int = 2) -> None:
    """cards: (label, title, body)"""
    items = []
    for label, title, body in cards:
        label_html = f'<div class="label">{label}</div>' if label else ""
        items.append(
            f'<div class="mini-card">{label_html}<h4>{title}</h4><p>{body}</p></div>'
        )
    cols = min(max(int(cols), 2), 4)
    st.markdown(
        f'<div class="mini-grid cols-{cols}">' + "".join(items) + "</div>",
        unsafe_allow_html=True,
    )


def clean_table(headers: Sequence[str], rows: Sequence[Sequence[str]], *, numeric_cols: Iterable[int] = ()) -> str:
    numeric = set(numeric_cols)
    head = "".join(
        f'<th class="{"num" if i in numeric else ""}">{h}</th>' for i, h in enumerate(headers)
    )
    body = []
    for row in rows:
        cells = "".join(
            f'<td class="{"num" if i in numeric else ""}">{cell}</td>' for i, cell in enumerate(row)
        )
        body.append(f"<tr>{cells}</tr>")
    return f'<div class="table-wrap"><table class="clean"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def show_table(headers: Sequence[str], rows: Sequence[Sequence[str]], *, numeric_cols: Iterable[int] = ()) -> None:
    st.markdown(clean_table(headers, rows, numeric_cols=numeric_cols), unsafe_allow_html=True)


def _set_sim_tab(key: str, idx: int) -> None:
    st.session_state[key] = idx


def sim_tabs(labels: Sequence[str], key: str) -> int:
    """Segmented simulation switcher. Only the active simulation is rendered."""
    if key not in st.session_state:
        st.session_state[key] = 0
    current = int(st.session_state[key])
    if current >= len(labels):
        current = 0
        st.session_state[key] = 0
    cols = st.columns(len(labels), gap="small")
    for i, (label, col) in enumerate(zip(labels, cols)):
        with col:
            st.button(
                label,
                key=f"{key}_{i}",
                on_click=_set_sim_tab,
                args=(key, i),
                type="primary" if i == current else "secondary",
                width="stretch",
            )
    st.markdown('<div class="sim-tab-rule"></div>', unsafe_allow_html=True)
    return int(st.session_state[key])


def source_links(topic_id: str) -> None:
    items = TOPIC_RESOURCES.get(topic_id, [])
    cards = []
    for title, why, url in items:
        cards.append(
            f'<a class="source-item" href="{esc(url)}" target="_blank" rel="noopener noreferrer">'
            f'<div><div class="s-title">{title}</div><div class="s-why">{why}</div></div>'
            f'<span class="arrow">↗</span></a>'
        )
    st.markdown(f'<div class="source-list">{"".join(cards)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Quiz
# ---------------------------------------------------------------------------

def _clear_quiz(qid: str) -> None:
    st.session_state.pop(f"quiz_res_{qid}", None)
    st.session_state.pop(f"quiz_ans_{qid}", None)


def quiz_block(
    qid: str,
    question: str,
    options: Sequence[str],
    correct: int,
    explanation: str,
) -> None:
    res_key = f"quiz_res_{qid}"
    ans_key = f"quiz_ans_{qid}"
    choice_key = f"quiz_choice_{qid}"
    st.markdown(
        f'<div class="quiz-box"><div class="q-label">Chequeo rápido</div>'
        f'<div class="q-text">{question}</div></div>',
        unsafe_allow_html=True,
    )
    choice = st.radio(
        "Elegí una opción",
        options=list(range(len(options))),
        format_func=lambda i: options[i],
        index=None,
        key=choice_key,
        label_visibility="collapsed",
        on_change=_clear_quiz,
        args=(qid,),
    )
    if st.button("Comprobar respuesta", key=f"quiz_btn_{qid}"):
        if choice is None:
            callout("warn", "Elegí una opción antes de comprobar.")
        else:
            ok = int(choice) == correct
            st.session_state[res_key] = ok
            st.session_state[ans_key] = int(choice)
            record_quiz(qid, ok)
    if res_key in st.session_state:
        ok = bool(st.session_state[res_key])
        chosen = st.session_state.get(ans_key)
        if ok:
            callout("ok", f"<strong>¡Correcto!</strong> {explanation}")
        else:
            picked = options[chosen] if isinstance(chosen, int) and 0 <= chosen < len(options) else ""
            callout(
                "danger",
                f"<strong>Todavía no.</strong> Elegiste «{esc(picked)}». Volvé a mirar la simulación o probá otra vez.",
            )


def topic_nav_footer(topic_id: str) -> None:
    ids = [t["id"] for t in TOPICS]
    idx = ids.index(topic_id)
    prev_id = ids[idx - 1] if idx > 0 else "inicio"
    next_id = ids[idx + 1] if idx < len(ids) - 1 else "biblioteca"
    prev_label = "←  Inicio" if idx == 0 else f'←  {TOPICS[idx - 1]["num"]} · {TOPICS[idx - 1]["short"]}'
    next_label = "Biblioteca y fuentes  →" if idx == len(ids) - 1 else f'{TOPICS[idx + 1]["num"]} · {TOPICS[idx + 1]["short"]}  →'
    st.markdown('<div class="divider-soft"></div>', unsafe_allow_html=True)
    c1, c2 = st.columns([1, 1])
    with c1:
        st.button(prev_label, key=f"prev_{topic_id}", on_click=set_nav, args=(prev_id,), width="stretch")
    with c2:
        st.button(next_label, key=f"next_{topic_id}", on_click=set_nav, args=(next_id,), width="stretch", type="primary")


def legend_row(items: Sequence[tuple[str, str]]) -> None:
    spans = "".join(
        f'<span><span class="legend-dot" style="background:{color}"></span>{esc(label)}</span>'
        for label, color in items
    )
    st.markdown(f'<div class="legend-row">{spans}</div>', unsafe_allow_html=True)


def parse_int_list(raw: str, *, minimum: int | None = None, maximum: int | None = None, limit: int = 14) -> tuple[list[int], str | None]:
    """Parse comma/space separated integers with friendly error messages."""
    cleaned = raw.replace(";", ",").replace("\n", ",")
    tokens = [tok.strip() for tok in cleaned.replace(" ", ",").split(",") if tok.strip()]
    values: list[int] = []
    for tok in tokens:
        try:
            value = int(tok)
        except ValueError:
            return [], f"«{tok}» no es un número entero. Usá valores separados por coma, por ejemplo: 8, 3, 5, 1."
        if minimum is not None and value < minimum:
            return [], f"El valor {value} es menor que el mínimo permitido ({minimum})."
        if maximum is not None and value > maximum:
            return [], f"El valor {value} es mayor que el máximo permitido ({maximum})."
        values.append(value)
    if not values:
        return [], "Ingresá al menos un número."
    if len(values) > limit:
        return [], f"Para visualizar bien las barras usá hasta {limit} valores (ingresaste {len(values)})."
    return values, None
