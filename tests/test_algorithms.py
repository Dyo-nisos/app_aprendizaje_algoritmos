import itertools
import math
import random

import pytest

from algorithms import analysis, design, graphs, sorting, structures, text


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def test_race_series_short():
    xs, ys = analysis.race_series("2n", 6)
    assert xs == [1, 2, 3, 4, 5, 6]
    assert ys == [2, 4, 8, 16, 32, 64]


def test_limit_classification():
    r = analysis.classify_limit("log", "n")
    assert r["kind"] == "little-o" and r["limit_label"] == "0"
    r = analysis.classify_limit("n2", "twon2")
    assert r["kind"] == "theta" and abs(r["limit_val"] - 0.5) < 1e-3
    r = analysis.classify_limit("fact", "2n")
    assert r["kind"] == "little-omega"
    r = analysis.classify_limit("nlog", "n")
    assert r["kind"] == "little-omega"
    assert len(r["x"]) == len(r["ratios"]) == 79
    assert all(x > 0 for x in r["ratios"])


def test_witness_quad():
    preset = analysis.PRESET_BY_KEY["quad"]
    st = analysis.witness_status(preset, 4.0, 6)
    assert st["valid"] is True
    assert st["needed_n0"] == 6
    st = analysis.witness_status(preset, 4.0, 5)
    assert st["valid"] is False
    st = analysis.witness_status(preset, 3.0, 50)
    assert st["valid"] is False and st["needed_n0"] is None
    series = analysis.witness_series(preset, 4.0, 6, 30)
    assert series["inside_viol"] == []
    assert 5 in series["before_viol"]
    assert 6 not in series["before_viol"]


def test_witness_other_presets():
    for key, c, expected in [("half", 2.0, 67), ("nlog", 3.0, 2), ("linear", 6.0, 40), ("cubic", 2.0, 10)]:
        preset = analysis.PRESET_BY_KEY[key]
        st = analysis.witness_status(preset, c, expected)
        assert st["valid"] is True, key
        assert st["needed_n0"] == expected, (key, st)


def test_master_cases():
    merge = analysis.master_analysis(2, 2, 1, 5)
    assert merge["case"] == 2 and merge["n"] == 32
    assert abs(merge["exact"] - 32 * 6) < 1e-9
    assert merge["theta"] == "Θ(n log n)"
    strassen = analysis.master_analysis(7, 2, 2, 4)
    assert strassen["case"] == 1
    assert abs(strassen["exact"] - 5261) < 1e-6
    assert strassen["leaves"] == 7**4
    assert strassen["theta"] == "Θ(n^2.807)"
    binary = analysis.master_analysis(1, 2, 0, 5)
    assert binary["case"] == 2 and abs(binary["exact"] - 6) < 1e-9
    assert binary["theta"] == "Θ(log n)"
    root = analysis.master_analysis(2, 2, 3, 5)
    assert root["case"] == 3
    expected = sum((2**k) * ((32 / 2**k) ** 3) for k in range(6))
    assert abs(root["exact"] - expected) < 1e-6


def test_tree_layout_counts():
    a = analysis.tree_layout(2, 2, 1.0, 4)
    assert a["full"] is True
    assert len(a["nodes"]) == 31
    assert len(a["edges"]) == 30
    big = analysis.tree_layout(6, 4, 1.0, 5)
    assert big["full"] is False
    assert len(big["nodes"]) == 1 + 6 + 4 * 12  # levels 0 and 1 complete, the rest capped at 12
    assert big["nodes"][0]["x_plot"] == pytest.approx(0.5)


def test_substitution_reaches_exact_total():
    master = analysis.master_analysis(2, 3, 1.0, 4)
    state = analysis.substitution_state(2, 3, 1.0, 4, 4)
    assert abs((state["accumulated"] + state["pending"]) - master["exact"]) < 1e-9
    assert "T(81)" in state["latex"]
    zero = analysis.substitution_state(2, 2, 0.0, 4, 2)
    assert zero["pending"] == 4 and zero["remaining_size"] == 4


# ---------------------------------------------------------------------------
# Sorting
# ---------------------------------------------------------------------------

ALGOS = list(sorting.STEP_GENERATORS)


@pytest.mark.parametrize("algo", ALGOS)
def test_sorting_steps_sorted_and_counted(algo):
    rng = random.Random(4)
    for values in ([5], [2, 1], [3, 3, 1, 3, 2], [rng.randint(-5, 20) for _ in range(12)]):
        steps = sorting.sort_steps(algo, list(values))
        assert steps[-1]["arr"] == sorted(values)
        assert steps[-1]["sorted"] == list(range(len(values)))
        comps, moves = sorting.COUNT_FUNCTIONS[algo](list(values))
        assert steps[-1]["comps"] == comps, (algo, values)
        assert steps[-1]["moves"] == moves, (algo, values)
        for s in steps:
            assert len(s["arr"]) == len(values)


def test_quick_worst_case_on_sorted():
    data = list(range(100))
    qc, _ = sorting.COUNT_FUNCTIONS["quick"](data)
    mc, _ = sorting.COUNT_FUNCTIONS["merge"](data)
    ic, _ = sorting.COUNT_FUNCTIONS["insertion"](data)
    assert qc == 99 * 100 // 2
    assert ic == 99
    assert mc < 100 * 7 + 100


def test_benchmark_shapes():
    rows = sorting.benchmark_data("random", sizes=(8, 16))
    assert len(rows) == 2 * len(ALGOS)
    for r in rows:
        assert r["comparisons"] > 0


def test_linear_binary_search():
    arr = sorting.make_search_array(31)
    for target in [arr[0], arr[len(arr) // 2], arr[-1], -5]:
        lin = sorting.linear_search_steps(arr, target)
        bin_ = sorting.binary_search_steps(arr, target)
        expected = arr.index(target) if target in arr else None
        assert lin["index"] == expected
        assert bin_["index"] == expected
        if expected is not None:
            assert bin_["comparisons"] <= math.ceil(math.log2(len(arr) + 1))
            assert lin["steps"][-1]["found"] is True
        else:
            assert lin["steps"][-1]["found"] is False
            assert bin_["steps"][-1]["found"] is False


# ---------------------------------------------------------------------------
# Structures
# ---------------------------------------------------------------------------

def test_hash_chaining_and_open_addressing():
    keys = [23, 45, 12, 34, 56, 78, 91]
    chain = structures.simulate_hash(keys, 7, "division", "chaining")
    assert sum(chain["occupancy"]) == len(keys)
    assert chain["collisions"] == sum(1 for b in chain["buckets"] if len(b) > 1)
    assert chain["avg_probe"] >= 1
    linear = structures.simulate_hash(keys, 13, "division", "linear")
    assert linear["inserted"] == len(keys)
    assert linear["rejected"] == []
    assert None not in linear["table"][: linear["inserted"]] or linear["table"].count(None) >= 0
    assert all(linear["table"][info["slot"]] == info["key"] for info in linear["key_info"])
    quad = structures.simulate_hash(keys, 17, "multiplication", "quadratic")
    assert quad["inserted"] == len(keys)
    assert quad["avg_probe"] >= 1
    # duplicate keys are ignored
    dup = structures.simulate_hash([1, 1, 2], 7, "division", "linear")
    assert dup["duplicates"] == [1] and dup["inserted"] == 2


def test_hash_open_addressing_rejects_when_full():
    res = structures.simulate_hash([1, 2, 3, 4, 5, 6], 5, "division", "linear")
    assert res["inserted"] + len(res["rejected"]) == 6
    assert res["load"] <= 1.0


@pytest.mark.parametrize("m", [3, 4, 5, 6])
def test_btree_properties(m):
    rng = random.Random(10 + m)
    keys = rng.sample(range(1, 200), 16)
    history = structures.btree_history(keys, m)
    for i, entry in enumerate(history):
        ok, errors, stats = structures.validate_btree(entry["root"], m)
        assert ok, (m, i, errors)
        if i > 0:
            assert stats["keys"] == len(set(keys[:i]))
    final = history[-1]["root"]
    layout = structures.btree_layout(final, m)
    assert layout["n_keys"] == len(keys)
    ok, errors, stats = structures.validate_btree(final, m)
    assert ok and stats["nodes"] == layout["n_nodes"]


def test_external_sort_plan():
    plan = structures.external_sort_plan(100_000, 8)
    assert plan["initial_runs"] == 12_500
    assert plan["fan_in"] == 7
    assert plan["passes"] == len(plan["runs_per_pass"]) - 1
    assert plan["runs_per_pass"][-1] == 1
    assert plan["total_io"] == 2 * 100_000 * (1 + plan["passes"])
    one = structures.external_sort_plan(50, 64)
    assert one["passes"] == 0 and one["total_io"] == 100
    two = structures.external_sort_plan(100, 64)
    assert two["passes"] == 1 and two["total_io"] == 400
    big = structures.external_sort_plan(100_000, 64)
    assert big["passes"] < plan["passes"]


# ---------------------------------------------------------------------------
# Text search
# ---------------------------------------------------------------------------

def test_prefix_function():
    assert text.prefix_function("ababaca") == [0, 0, 1, 2, 3, 0, 1]
    assert text.prefix_function("aaaa") == [0, 1, 2, 3]
    assert text.prefix_function("abc") == [0, 0, 0]


@pytest.mark.parametrize("algorithm", list(text.SEARCH_FUNCTIONS))
def test_search_matches_naive_random(algorithm):
    rng = random.Random(21)
    fn = text.SEARCH_FUNCTIONS[algorithm]
    for _ in range(80):
        n = rng.randint(1, 30)
        m = rng.randint(1, 6)
        hay = "".join(rng.choice("ab") for _ in range(n))
        needle = "".join(rng.choice("ab") for _ in range(m))
        expected = [i for i in range(n - m + 1) if hay[i:i + m] == needle]
        got = fn(hay, needle)
        assert got["matches"] == expected, (algorithm, hay, needle, got["matches"], expected)
        # verify each step keeps the compared window inside bounds
        for step in got["steps"]:
            assert 0 <= step["start"] < max(n, 1)
            for idx in step["compared"]:
                assert step["start"] <= idx < step["start"] + m
                assert 0 <= idx < n


def test_search_special_cases():
    for algorithm, fn in text.SEARCH_FUNCTIONS.items():
        assert fn("abc", "abcd")["matches"] == []
        r = fn("aaaa", "aa")
        assert r["matches"] == [0, 1, 2], algorithm
        r = fn("abc", "abc")
        assert r["matches"] == [0] and r["steps"][0]["match"] is True
        assert fn("abc", "")["matches"] == []
    rk = text.rabin_karp_search("aaaaaab", "aaaaab")
    assert rk["matches"] == [1]
    # force a hash collision by using a tiny modulus and base
    coll = text.rabin_karp_search("abcabd", "abd", base=2, mod=3)
    assert coll["matches"] == [3]


def test_highlight_and_alignment_html():
    html = text.highlight_matches_html("abracadabra", [0, 7], 4)
    assert html.count("<mark>") == 2
    res = text.naive_search("abracadabra", "abra")
    html_align = text.alignment_html("abracadabra", "abra", res["steps"][0])
    assert "align-wrap" in html_align and "match" in html_align


# ---------------------------------------------------------------------------
# Graphs
# ---------------------------------------------------------------------------

def test_bfs_dfs_presets():
    for preset in graphs.BFS_PRESETS.values():
        nodes, edges = preset["nodes"], preset["edges"]
        bfs = graphs.bfs_steps(nodes, edges, "A")
        dfs = graphs.dfs_steps(nodes, edges, "A")
        assert sorted(bfs["order"]) == sorted(nodes)
        assert sorted(dfs["order"]) == sorted(nodes)
        assert bfs["dist"]["A"] == 0
        assert len(bfs["steps"]) >= 1
        # forest tree edges count = visited - 1 (connected presets)
        assert len(bfs["steps"][-1]["tree_edges"]) == len(nodes) - 1
        assert len(dfs["steps"][-1]["tree_edges"]) == len(nodes) - 1


def test_dijkstra_and_bellman_ford_presets():
    p = graphs.DIJKSTRA_PRESETS["ciudad"]
    d = graphs.dijkstra(p["nodes"], p["edges"], "A")
    b = graphs.bellman_ford(p["nodes"], p["edges"], "A")
    assert d["dist"]["F"] == 13 and b["dist"]["F"] == 13
    assert not b["negative_cycle"]
    for row in graphs.final_distances_table(p["nodes"], d, b):
        assert row["same"]
    assert graphs.shortest_path(d["prev"], "A", "F") == ["A", "C", "B", "D", "E", "F"]

    p = graphs.DIJKSTRA_PRESETS["negativa"]
    d = graphs.dijkstra(p["nodes"], p["edges"], "S")
    b = graphs.bellman_ford(p["nodes"], p["edges"], "S")
    assert d["dist"]["A"] == 2 and d["dist"]["C"] == 3
    assert b["dist"]["A"] == 1 and b["dist"]["C"] == 2
    assert not b["negative_cycle"]
    rows = {r["node"]: r for r in graphs.final_distances_table(p["nodes"], d, b)}
    assert rows["A"]["same"] is False

    p = graphs.DIJKSTRA_PRESETS["ciclo"]
    b = graphs.bellman_ford(p["nodes"], p["edges"], "S")
    assert b["negative_cycle"] is True
    assert b["detect_edge"] is not None


def test_prim_kruskal_presets():
    for name, p in graphs.MST_PRESETS.items():
        prim = graphs.prim_steps(p["nodes"], p["edges"], p["start"])
        krus = graphs.kruskal_steps(p["nodes"], p["edges"])
        assert prim["connected"] and krus["connected"], name
        assert abs(prim["total"] - krus["total"]) < 1e-9
        assert len(prim["mst"]) == len(krus["mst"]) == len(p["nodes"]) - 1
        # no cycles in Prim's selected edges
        uf = graphs.UnionFind(p["nodes"])
        for u, v, _ in prim["mst"]:
            assert uf.union(u, v)
        uf = graphs.UnionFind(p["nodes"])
        for u, v, _ in krus["mst"]:
            assert uf.union(u, v)
    # disconnected graph: both build the same minimum spanning forest
    prim = graphs.prim_steps(list("ABCD"), [("A", "B", 1), ("C", "D", 2)], "A")
    krus = graphs.kruskal_steps(list("ABCD"), [("A", "B", 1), ("C", "D", 2)])
    assert not prim["connected"] and not krus["connected"]
    assert prim["total"] == krus["total"] == 3.0
    assert len(prim["mst"]) == len(krus["mst"]) == 2


def test_topological_sort():
    p = graphs.TOPO_PRESETS["dag"]
    res = graphs.topo_steps(p["nodes"], p["edges"])
    assert not res["has_cycle"] and len(res["order"]) == len(p["nodes"])
    pos = {n: i for i, n in enumerate(res["order"])}
    for u, v in p["edges"]:
        assert pos[u] < pos[v]
    cyc = graphs.topo_steps(graphs.TOPO_PRESETS["ciclo"]["nodes"], graphs.TOPO_PRESETS["ciclo"]["edges"])
    assert cyc["has_cycle"] and cyc["blocked"]
    layout = graphs.dag_layout(p["nodes"], p["edges"])
    assert len(layout) == len(p["nodes"])


# ---------------------------------------------------------------------------
# Design paradigms
# ---------------------------------------------------------------------------

def test_knapsack_against_bruteforce():
    rng = random.Random(8)
    for _ in range(30):
        n = rng.randint(1, 7)
        items = [{"name": f"i{i}", "weight": rng.randint(1, 8), "value": rng.randint(0, 15)} for i in range(n)]
        cap = rng.randint(1, 15)
        res = design.knapsack_dp(items, cap)
        best = 0
        for mask in range(1 << n):
            w = sum(items[i]["weight"] for i in range(n) if mask >> i & 1)
            if w <= cap:
                best = max(best, sum(items[i]["value"] for i in range(n) if mask >> i & 1))
        assert res["value"] == best
        assert sum(items[i]["weight"] for i in res["chosen"]) == res["weight_used"] <= cap
        assert sum(items[i]["value"] for i in res["chosen"]) == res["value"]
        assert len(res["table"]) == n + 1 and len(res["table"][0]) == cap + 1
        assert res["path"][0] == (n, cap) and res["path"][-1] == (0, res["path"][-1][1])


def test_coin_change_counterexample():
    res = design.solve_coins([1, 3, 4], 6)
    assert res["greedy"]["possible"] and res["greedy"]["count"] == 3
    assert res["optimal"]["count"] == 2 and sorted(res["optimal"]["coins"]) == [3, 3]
    assert res["equal"] is False
    assert res["counterexample"] == 6
    res = design.solve_coins([1, 5, 10, 25], 30)
    assert res["equal"] is True and res["counterexample"] is None
    res = design.solve_coins([2, 4], 5)
    assert res["greedy"]["possible"] is False and res["optimal"]["possible"] is False
    res = design.solve_coins([1, 4, 5], 8)
    assert res["counterexample"] == 8  # greedy 5+1+1+1 (4) vs 4+4 (2)
    assert design.solve_coins([1, 3, 4], 6)["dp_limit"][6] == 2


def test_nqueens_counts():
    expected = {4: 2, 5: 10, 6: 4, 7: 40, 8: 92}
    for n, count in expected.items():
        res = design.solve_nqueens(n)
        assert len(res["solutions"]) == count, n
        for sol in res["solutions"]:
            assert len(set(sol)) == n
            assert len({r - c for r, c in enumerate(sol)}) == n
            assert len({r + c for r, c in enumerate(sol)}) == n
    assert design.nqueens_counts(8) == expected


def test_search_arrays_sorted():
    for n in (8, 16, 31, 48):
        arr = sorting.make_search_array(n)
        assert arr == sorted(arr) and len(arr) == len(set(arr)) == n
