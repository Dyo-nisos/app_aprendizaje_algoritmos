"""Topic 07: algorithm design paradigms."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from algorithms import design
from core import theme as T
from core import ui
from core.content import TOPIC_BY_ID

TOPIC_ID = "diseno"
TOPIC = TOPIC_BY_ID[TOPIC_ID]

DEFAULT_ITEMS = pd.DataFrame(
    [
        {"nombre": "Agua", "peso": 2, "valor": 3},
        {"nombre": "Comida", "peso": 3, "valor": 4},
        {"nombre": "Libro", "peso": 1, "valor": 2},
        {"nombre": "Brújula", "peso": 4, "valor": 5},
        {"nombre": "Botiquín", "peso": 5, "valor": 8},
    ]
)


def _coin_preset(text: str, amount: int | None = None) -> None:
    st.session_state["coin_text"] = text
    if amount is not None:
        st.session_state["coin_amount"] = int(amount)


def _set_amount(amount: int) -> None:
    st.session_state["coin_amount"] = int(amount)


def _nq_delta(delta: int, total: int) -> None:
    cur = int(st.session_state.get("nq_idx", 1))
    st.session_state["nq_idx"] = max(1, min(total, cur + delta))


def _coin_chips(coins: list[int], cls: str = "") -> str:
    if not coins:
        return '<span class="small-muted">sin monedas</span>'
    return " ".join(f'<span class="node-chip {cls}">{c}</span>' for c in sorted(coins, reverse=True))


def _tab_knapsack() -> None:
    left, right = st.columns([0.92, 2.0], gap="large")
    with left:
        st.markdown('<div class="formula-label">Tus ítems (editables)</div>', unsafe_allow_html=True)
        edited = st.data_editor(
            DEFAULT_ITEMS, key="knap_items", num_rows="dynamic", hide_index=True, height=236, width="stretch",
            column_config={
                "nombre": st.column_config.TextColumn("ítem", width=104, required=False),
                "peso": st.column_config.NumberColumn("peso", min_value=0, max_value=99, step=1, width=58),
                "valor": st.column_config.NumberColumn("valor", min_value=0, max_value=999, step=1, width=58),
            },
        )
        capacity = st.slider("Capacidad de la mochila", min_value=1, max_value=20, value=8, step=1, key="knap_cap")
    # Validate items
    items: list[dict] = []
    dropped = 0
    for i, row in edited.iterrows():
        name_val = row.get("nombre")
        if name_val is None or (isinstance(name_val, float) and math.isnan(name_val)):
            name = ""
        else:
            name = str(name_val).strip()
        raw_w, raw_v = row.get("peso"), row.get("valor")
        try:
            w = int(raw_w)
            v = int(raw_v)
        except (TypeError, ValueError):
            dropped += 1
            continue
        if w <= 0 or v < 0:
            dropped += 1
            continue
        if len(items) >= 8:
            dropped += 1
            continue
        items.append({"name": name or f"Ítem {len(items) + 1}", "weight": w, "value": v})
    if dropped:
        ui.callout("warn", f"Se ignoraron {dropped} fila(s) con peso ≤ 0, valor negativo o más de 8 ítems.")
    if not items:
        with right:
            ui.callout("warn", "Agregá al menos un ítem con peso positivo y valor ≥ 0 para llenar la mochila.")
        return
    res = design.knapsack_dp(items, int(capacity))
    n = res["n"]
    C = res["capacity"]
    with right:
        fig = go.Figure()
        fig.add_trace(
            go.Heatmap(
                z=res["table"], x=list(range(C + 1)), y=list(range(n + 1)),
                colorscale=[[0, "#FBF8F1"], [0.5, "#E6F1EC"], [1, "#B7DDD0"]],
                showscale=False, text=res["table"], texttemplate="%{text}",
                textfont=dict(size=11, color=T.INK, family=T.FONT_MONO),
                xgap=2, ygap=2, hoverongaps=False,
                hovertemplate="Capacidad c = %{x}<br>Fila i = %{y}<br>Mejor valor = %{z}<extra></extra>",
            )
        )
        path_i = [p[0] for p in res["path"]]
        path_c = [p[1] for p in res["path"]]
        # Put markers on the top-left corner of each visited cell so cell values stay readable.
        fig.add_trace(
            go.Scatter(
                x=[c - 0.37 for c in path_c], y=[i - 0.36 for i in path_i], mode="lines+markers", name="Reconstrucción",
                line=dict(color=T.CORAL, width=2.6), marker=dict(size=6.5, color=T.CORAL, line=dict(color="#FFFDF8", width=1.4)),
                text=[f"i = {i}, c = {c}" for i, c in res["path"]],
                hovertemplate="%{text}<extra>camino de la solución</extra>",
            )
        )
        y_labels = ["∅ · sin ítems"] + [f"{i + 1} · {it['name'][:12]}" for i, it in enumerate(items)]
        ui.base_layout(fig, height=max(350, 140 + 44 * (n + 1)), x_title="capacidad disponible c", showlegend=False,
                       margin=dict(l=118, r=22, t=24, b=54))
        fig.update_xaxes(tickmode="array", tickvals=list(range(C + 1)), showgrid=False)
        fig.update_yaxes(tickmode="array", tickvals=list(range(n + 1)), ticktext=y_labels, showgrid=False, autorange="reversed")
        ui.plot(fig, key="plot_knapsack")
        ui.legend_row([("Cada celda = mejor valor usando los primeros i ítems con capacidad c", "#B7DDD0"),
                       ("Puntos coral = esquinas de las celdas del camino de reconstrucción", T.CORAL)])
        chosen_names = [items[i]["name"] for i in res["chosen"]]
        if chosen_names:
            ui.callout(
                "ok",
                f"<strong>Valor máximo = {ui.sp(res['value'])}</strong> con peso <strong>{res['weight_used']} / {C}</strong>. "
                f"Ítems elegidos: <strong>{', '.join(ui.esc(x) for x in chosen_names)}</strong>. "
                "El camino coral muestra cómo se reconstruye la decisión desde la celda final.",
                title="Solución óptima:",
            )
        else:
            ui.callout("tip", "Ningún ítem entra en la capacidad elegida: el valor máximo es 0.", title="Solución óptima:")
    ui.stat_row(
        [
            {"k": "Valor óptimo", "v": ui.sp(res["value"]), "small": True, "accent": "green"},
            {"k": "Peso utilizado", "v": f"{res['weight_used']} / {C}", "small": True, "accent": "amber"},
            {"k": "Ítems elegidos", "v": str(len(res["chosen"])), "small": True, "accent": "coral"},
            {"k": "Estados DP calculados", "v": ui.sp(res["states"]), "small": True, "accent": "blue", "s": "(n + 1)(C + 1)"},
            {"k": "Subconjuntos posibles", "v": ui.sp(res["subsets"]), "small": True, "accent": "violet", "s": "2ⁿ: fuerza bruta"},
        ]
    )
    ui.callout(
        "insight",
        "La programación dinámica llena una tabla de (n+1)(C+1) estados en O(n·C). La fuerza bruta revisaría 2ⁿ subconjuntos. "
        "Para cada celda decidís entre <strong>no llevar</strong> el ítem i (heredar la fila de arriba) o <strong>llevarlo</strong> "
        "(valor del ítem + mejor solución con la capacidad restante). Ojo: O(n·C) es pseudopolinomial, depende de que C sea chico.",
        title="Por qué esto es programación dinámica:",
    )


def _tab_coins() -> None:
    st.session_state.setdefault("coin_text", "1, 3, 4")
    st.session_state.setdefault("coin_amount", 6)
    left, right = st.columns([0.82, 2.08], gap="large")
    with left:
        raw = st.text_input("Monedas (enteros separados por coma)", key="coin_text", max_chars=70)
        st.markdown('<div class="formula-label" style="margin-top:.3rem">Sistemas de ejemplo</div>', unsafe_allow_html=True)
        p1, p2 = st.columns(2, gap="small")
        with p1:
            st.button("1, 5, 10, 25", key="coin_preset_us", on_click=_coin_preset, args=("1, 5, 10, 25", 30), width="stretch")
        with p2:
            st.button("1, 3, 4", key="coin_preset_bad", on_click=_coin_preset, args=("1, 3, 4", 6), width="stretch")
        coins, error = ui.parse_int_list(raw, minimum=1, maximum=50, limit=8)
        if not error:
            amount = st.slider("Monto a formar", min_value=1, max_value=30, step=1, key="coin_amount")
            res = design.solve_coins(coins, int(amount))
            ce = res["counterexample"]
            if ce is not None and ce <= 30:
                st.button(f"Ir al contraejemplo (monto {ce})", key="coin_go_ce", on_click=_set_amount, args=(ce,), width="stretch")
            elif ce is not None:
                st.button(f"El menor contraejemplo está en monto {ce} (fuera del slider)", key="coin_go_ce_disabled", disabled=True, width="stretch")
            else:
                st.button("Sin contraejemplo hasta 200", key="coin_go_ce_none", disabled=True, width="stretch")
        else:
            amount = 0
            res = None
    if error:
        with right:
            ui.callout("warn", error)
        return
    assert res is not None
    g, o = res["greedy"], res["optimal"]
    with left:
        st.markdown(
            '<div class="mini-card" style="margin-top:.55rem"><div class="label">Por qué greedy no siempre gana</div>'
            '<p>Greedy agarra la moneda más grande que entra en lo que falta. Es rápido y funciona con sistemas canónicos '
            "(como 1, 5, 10, 25), pero puede arrepentirse: una moneda grande temprano puede obligar a muchas chicas después. "
            "La programación dinámica compara todas las opciones y garantiza el óptimo.</p></div>",
            unsafe_allow_html=True,
        )
    with right:
        g_count = "sin solución" if not g["possible"] else f"{g['count']} moneda{'s' if g['count'] != 1 else ''}"
        o_count = "sin solución" if not o["possible"] else f"{o['count']} moneda{'s' if o['count'] != 1 else ''}"
        st.markdown(
            '<div class="mini-grid cols-2" style="margin-top:0;margin-bottom:.2rem">'
            f'<div class="mini-card"><div class="label">Voraz / Greedy</div>'
            f'<h4>{g_count}</h4><div style="margin-top:.35rem">{_coin_chips(g["coins"], "amber")}</div>'
            + (f'<p style="margin-top:.4rem">No pudo formar {res["amount"]}: sobraron {g["remaining"]}.</p>' if not g["possible"] else "")
            + '</div>'
            f'<div class="mini-card"><div class="label">Óptimo · Programación dinámica</div>'
            f'<h4>{o_count}</h4><div style="margin-top:.35rem">{_coin_chips(o["coins"], "")}</div>'
            + (f'<p style="margin-top:.4rem">Es imposible formar {res["amount"]} con estas monedas.</p>' if not o["possible"] else "")
            + '</div></div>',
            unsafe_allow_html=True,
        )
        if not g["possible"] and not o["possible"]:
            ui.callout("danger", f"Ninguna de las dos estrategias puede formar {res['amount']} con las monedas {res['coins']}: el monto es inalcanzable (sin una moneda 1 y con denominaciones que no suman el resto).", title="Sin solución:")
        elif not g["possible"] and o["possible"]:
            ui.callout("danger", f"Greedy se queda trabado (le sobran {g['remaining']}), mientras que la programación dinámica sí encuentra una solución con {o['count']} monedas.", title="Greedy falla:")
        elif res["equal"]:
            ui.callout("ok", f"Para el monto {res['amount']}, greedy y la programación dinámica usan la misma cantidad de monedas: {g_count}. Que coincidan en un monto no prueba que greedy sea siempre correcto.", title="Empate en este monto:")
        else:
            ui.callout("danger", f"Para el monto {res['amount']}, greedy usa {g['count']} monedas y la solución óptima usa {o['count']}: {sorted(g['coins'], reverse=True)} vs {sorted(o['coins'], reverse=True)}.", title="Greedy se equivoca:")

        ch1, ch2 = st.columns(2, gap="medium")
        with ch1:
            gv = g["count"] if g["possible"] else 0
            ov = o["count"] if o["possible"] else 0
            fig = go.Figure(
                go.Bar(
                    x=["Greedy", "Óptimo (DP)"], y=[gv, ov],
                    marker=dict(color=[T.AMBER, T.GREEN], line=dict(width=0)),
                    text=[str(gv) if g["possible"] else "sin solución", str(ov) if o["possible"] else "sin solución"],
                    textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}: %{y} monedas<extra></extra>",
                )
            )
            ui.base_layout(fig, height=290, y_title="monedas usadas", showlegend=False, margin=dict(l=54, r=22, t=28, b=44))
            fig.update_yaxes(rangemode="tozero", dtick=1 if max(gv, ov, 1) <= 8 else None)
            ui.plot(fig, key="plot_coins_bars")
        with ch2:
            amounts = list(range(0, 31))
            dp_curve = res["dp_limit"][:31]
            ys = [None if math.isinf(v) else int(v) for v in dp_curve]
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=amounts, y=ys, mode="lines+markers", name="Óptimo DP",
                line=dict(color=T.GREEN, width=2.8), marker=dict(size=4.5),
                hovertemplate="monto %{x}: %{y} monedas<extra></extra>",
            ))
            fig.add_trace(go.Scatter(
                x=[res["amount"]], y=[ov if o["possible"] else None], mode="markers", name="Monto actual (óptimo)",
                marker=dict(size=11, color=T.GREEN, line=dict(color="#FFFDF8", width=2)),
                hovertemplate="monto actual %{x}: %{y} monedas<extra></extra>",
            ))
            if g["possible"]:
                fig.add_trace(go.Scatter(
                    x=[res["amount"]], y=[g["count"]], mode="markers", name="Monto actual (greedy)",
                    marker=dict(size=10, color=T.AMBER, symbol="diamond", line=dict(color="#FFFDF8", width=1.5)),
                    hovertemplate="monto actual %{x}: greedy usa %{y}<extra></extra>",
                ))
            ui.base_layout(fig, height=290, x_title="monto", y_title="mínimo de monedas", showlegend=False, margin=dict(l=54, r=18, t=24, b=44))
            fig.update_xaxes(dtick=5)
            fig.update_yaxes(rangemode="tozero", dtick=1 if max([v for v in ys if v is not None] + [1]) <= 10 else None)
            ui.plot(fig, key="plot_coins_curve")
        ui.legend_row([("Curva óptima (DP)", T.GREEN), ("Monto actual: óptimo", T.GREEN), ("Monto actual: greedy", T.AMBER)])

    ce = res["counterexample"]
    if ce is not None:
        g_ce = design.greedy_change(res["coins"], ce)
        o_ce = design.optimal_change(res["coins"], ce)
        ui.callout(
            "warn",
            f"Con las monedas {res['coins']}, greedy falla por primera vez en el monto <strong>{ce}</strong>: "
            f"usa {g_ce['count']} monedas ({sorted(g_ce['coins'], reverse=True)}) y la solución óptima usa {o_ce['count']} "
            f"({sorted(o_ce['coins'], reverse=True)}). Por eso el sistema <strong>no es canónico</strong>.",
            title="Contraejemplo encontrado:",
        )
    else:
        ui.callout(
            "tip",
            f"Greedy coincide con la solución óptima para todos los montos del 1 al {res['canonical_limit']}. "
            "Eso sugiere que el sistema es canónico, pero no es una prueba formal: para demostrarlo habría que probar que vale para todo monto.",
            title="Sin contraejemplos hasta 200:",
        )
    ui.stat_row(
        [
            {"k": "Monedas", "v": ", ".join(str(c) for c in sorted(res["coins"], reverse=True)), "small": True, "accent": "blue"},
            {"k": "Monto", "v": str(res["amount"]), "small": True, "accent": "amber"},
            {"k": "Greedy", "v": "sin solución" if not g["possible"] else f"{g['count']} monedas", "small": True, "accent": "amber"},
            {"k": "Óptimo DP", "v": "sin solución" if not o["possible"] else f"{o['count']} monedas", "small": True, "accent": "green"},
            {"k": "Menor contraejemplo (≤200)", "v": str(ce) if ce is not None else "ninguno", "small": True, "accent": "coral"},
        ]
    )


def _board_html(solution: tuple[int, ...], n: int) -> str:
    queens = {row: col for row, col in enumerate(solution)}
    cells = []
    for r in range(n):
        for c in range(n):
            light = (r + c) % 2 == 0
            cls = "q-cell q-light" if light else "q-cell q-dark"
            piece = '<div class="queen-piece">♛</div>' if queens.get(r) == c else ""
            cells.append(f'<div class="{cls}">{piece}</div>')
    return f'<div class="queens-board" style="grid-template-columns:repeat({n},1fr);grid-template-rows:repeat({n},1fr)">{"".join(cells)}</div>'


def _tab_nqueens() -> None:
    left, right = st.columns([0.82, 2.08], gap="large")
    with left:
        n = st.slider("Tamaño del tablero N", min_value=4, max_value=9, value=6, step=1, key="nq_n")
    solved = design.solve_nqueens(int(n))
    solutions = solved["solutions"]
    stats = solved["stats"]
    total = len(solutions)
    if st.session_state.get("nq_sig") != n:
        st.session_state["nq_sig"] = n
        st.session_state["nq_idx"] = 1
    st.session_state.setdefault("nq_idx", 1)
    if st.session_state["nq_idx"] > total:
        st.session_state["nq_idx"] = total
    with left:
        p1, p2 = st.columns(2, gap="small")
        with p1:
            st.button("◀ Anterior", key="nq_prev", on_click=_nq_delta, args=(-1, total), disabled=st.session_state["nq_idx"] <= 1, width="stretch")
        with p2:
            st.button("Siguiente ▶", key="nq_next", on_click=_nq_delta, args=(1, total), disabled=st.session_state["nq_idx"] >= total, width="stretch")
        idx = st.slider("Solución", min_value=1, max_value=total, step=1, key="nq_idx")
        st.markdown(
            f'<div class="mini-card" style="margin-top:.5rem"><div class="label">Cómo busca el backtracking</div>'
            f'<p>Coloca una reina por fila. En cada fila prueba columnas de izquierda a derecha y descarta las que comparten '
            "columna o diagonal con una reina ya puesta ( diagonales r−c y r+c ). Si ninguna columna sirve, "
            "vuelve atrás y cambia la reina anterior. Cuando completa las N filas, registra una solución.</p></div>",
            unsafe_allow_html=True,
        )
        sol = solutions[int(idx) - 1]
        ui.callout("ok", f"<strong>Solución {int(idx)} de {total}</strong> para N = {n}. Ninguna pareja de reinas se ataca.", title="Tablero:")
    with right:
        board_col, chart_col = st.columns([0.9, 1.15], gap="large")
        with board_col:
            st.markdown(_board_html(sol, int(n)), unsafe_allow_html=True)
            pos = ", ".join(f"({r + 1},{c + 1})" for r, c in enumerate(sol))
            st.markdown(f'<div class="small-muted" style="margin-top:.5rem">Reinas por fila (fila, columna): <span style="font-family:var(--mono);font-size:.78rem">{pos}</span></div>', unsafe_allow_html=True)
        with chart_col:
            counts = design.nqueens_counts(9)
            xs = sorted(counts)
            ys = [counts[k] for k in xs]
            fig = go.Figure(
                go.Bar(
                    x=[str(k) for k in xs], y=ys,
                    marker=dict(color=[T.AMBER if k == n else "#B9D2C7" for k in xs], line=dict(width=0)),
                    text=[str(v) for v in ys], textposition="outside", cliponaxis=False,
                    hovertemplate="N = %{x}<br>%{y} soluciones<extra></extra>",
                )
            )
            ui.base_layout(fig, height=315, x_title="N (reinas)", y_title="soluciones distintas", showlegend=False, margin=dict(l=54, r=18, t=28, b=46))
            fig.update_xaxes(type="category")
            fig.update_yaxes(rangemode="tozero")
            ui.plot(fig, key="plot_nqueens")
            ui.legend_row([(f"Tu N = {n}", T.AMBER), ("Otros N", "#B9D2C7")])
        solved_pct = (stats["pruned"] / stats["tried"] * 100) if stats["tried"] else 0
        ui.callout(
            "insight",
            f"Para N = {n}, el backtracking encontró <strong>{total} soluciones</strong> explorando <strong>{ui.sp(stats['nodes'])} nodos</strong> "
            f"y descartando <strong>{ui.sp(stats['pruned'])}</strong> de {ui.sp(stats['tried'])} intentos ({ui.sp(solved_pct, 1)} %). "
            f"Probar todas las permutaciones costaría N! = {ui.sp(math.factorial(int(n)))}: podar las columnas y diagonales en cuanto chocan reduce enormemente el espacio de búsqueda. "
            "Aun así, el peor caso sigue siendo exponencial; backtracking no hace magia, solo evita caminos muertos.",
            title="Lo que muestran los números:",
        )
    ui.stat_row(
        [
            {"k": "Soluciones para N", "v": str(total), "small": True, "accent": "green"},
            {"k": "Permutaciones N!", "v": ui.sp(math.factorial(int(n))), "small": True, "accent": "coral"},
            {"k": "Nodos explorados", "v": ui.sp(stats["nodes"]), "small": True, "accent": "blue"},
            {"k": "Intentos de colocar", "v": ui.sp(stats["tried"]), "small": True, "accent": "amber"},
            {"k": "Intentos podados", "v": ui.sp(stats["pruned"]), "small": True, "accent": "violet", "s": f"{ui.sp(solved_pct, 1)} % del total"},
        ]
    )


def render() -> None:
    ui.topic_header(TOPIC)
    ui.tldr(
        "No hay una técnica que gane siempre. La pregunta de diseño es: <strong>¿los subproblemas se repiten?, "
        "¿puedo tomar una decisión local segura?, ¿necesito explorar y retroceder?, ¿los subproblemas son independientes?</strong> "
        "Cada respuesta te acerca a una técnica distinta."
    )

    ui.section_head("Mapa conceptual", "Cinco paradigmas y su señal", tight=True)
    ui.show_table(
        ["Técnica", "Señal para reconocerla", "Qué te da", "Ejemplos en el curso"],
        [
            ["<strong>Divide y vencerás</strong>", "El problema se parte en subproblemas independientes más chicos del mismo tipo.", "Recurrencia T(n)=aT(n/b)+f(n); se resuelve con el Teorema Maestro.", "Merge sort, búsqueda binaria, Strassen, Karatsuba."],
            ["<strong>Programación dinámica</strong>", "Los subproblemas se repiten y el óptimo se arma con óptimos de subproblemas (subestructura óptima).", "Tabla o memoización; tiempo polinomial en la cantidad de estados.", "Mochila 0/1, LCS, distancia de edición, cambio de monedas."],
            ["<strong>Voraces (greedy)</strong>", "Una elección local parece segura y no hace falta reconsiderarla.", "Algoritmo simple y rápido, pero necesita prueba de correctitud (propiedad de corte o de intercambio).", "Dijkstra, Prim, Kruskal, cambio de monedas canónico, actividad con mayor compatibilidad."],
            ["<strong>Backtracking</strong>", "Hay que explorar un espacio de soluciones con restricciones y podar ramas muertas.", "Búsqueda sistemática con retroceso; puede ser exponencial en el peor caso.", "N reinas, sudoku, subconjuntos, laberintos."],
            ["<strong>Branch & bound / aleatorizados</strong>", "Optimización con cotas, o cuando la aleatoriedad simplifica el algoritmo.", "Poda por cota; algoritmos Las Vegas (siempre correctos) o Monte Carlo (error acotado).", "Mochila con cota, Quickselect aleatorio, Quicksort aleatorio."],
        ],
    )
    row = st.columns(2, gap="medium")
    with row[0]:
        ui.formula_card(
            "Programación dinámica: mochila 0/1",
            r"OPT(i,c)=\max\bigl\{OPT(i-1,c),\; v_i+OPT(i-1,c-w_i)\bigr\}\quad (w_i\le c)"
            r"\qquad OPT(0,c)=0",
            "Si el ítem i no entra, OPT(i,c) = OPT(i−1,c). Cada estado se calcula una sola vez: O(n·C) tiempo.",
        )
    with row[1]:
        ui.formula_card(
            "Backtracking: espacio de búsqueda podado",
            r"\begin{gathered}"
            r"\text{Solución} \in \{0,\dots,N-1\}^N \quad\text{con} \\[3pt]"
            r"c_r \neq c_{r'},\qquad r-c_r \neq r'-c_{r'},\qquad r+c_r \neq r'+c_{r'}"
            r"\end{gathered}",
            "Para N reinas: una columna por fila y sin compartir diagonales. El árbol de recursión se poda en cuanto una reina choca con otra.",
        )
    ui.callout(
        "tip",
        "Tres preguntas antes de programar: <strong>(1)</strong> ¿los subproblemas se superponen? → DP. "
        "<strong>(2)</strong> ¿una decisión local segura nunca hay que deshacerla? → voraz, y a probar la propiedad de corte. "
        "<strong>(3)</strong> ¿los subproblemas son independientes? → divide y vencerás. Si hay que explorar y descartar, → backtracking.",
        title="Cómo elegir la técnica:",
    )

    ui.section_head("Simulaciones", "Tres paradigmas para tocar y romper", "Editá ítems, monedas o el tamaño del tablero y mirá qué cambia y por qué.")
    active = ui.sim_tabs(["Mochila 0/1 (DP)", "Cambio de monedas (voraz vs óptimo)", "N reinas (backtracking)"], "sim_diseno")
    if active == 0:
        _tab_knapsack()
    elif active == 1:
        _tab_coins()
    else:
        _tab_nqueens()

    ui.section_head("Cierre", "Chequeo y bibliografía", tight=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        ui.quiz_block(
            "diseno_1",
            "Tenés monedas de {1, 3, 4} y querés formar exactamente 6. ¿Qué da la solución óptima y qué hace el algoritmo voraz?",
            [
                "Ambos usan 2 monedas: 4 + 2, porque greedy acierta.",
                "El voraz usa 3 monedas (4 + 1 + 1); la programación dinámica usa 2 (3 + 3).",
                "El voraz usa 2 monedas (4 + 2); la programación dinámica usa 3.",
                "Ninguno puede formar 6 con esas monedas.",
            ],
            1,
            "Greedy elige 4, luego 1, luego 1: 3 monedas. La DP descubre que 3 + 3 usa 2 monedas. Por eso {1, 3, 4} no es un sistema canónico y greedy no garantiza el óptimo.",
        )
    with right:
        ui.section_head("Bibliografía del tema", "Para leer y ampliar", tight=True)
        ui.source_links(TOPIC_ID)
    ui.topic_nav_footer(TOPIC_ID)
