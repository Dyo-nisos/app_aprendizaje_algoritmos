"""Design paradigms: 0/1 knapsack, coin change and N-Queens backtracking."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

# ---------------------------------------------------------------------------
# 0/1 Knapsack (dynamic programming)
# ---------------------------------------------------------------------------

def knapsack_dp(items: list[dict], capacity: int) -> dict:
    n = len(items)
    C = int(capacity)
    table = [[0] * (C + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w_i = int(items[i - 1]["weight"])
        v_i = int(items[i - 1]["value"])
        for c in range(C + 1):
            best = table[i - 1][c]
            if w_i <= c:
                take = v_i + table[i - 1][c - w_i]
                if take > best:
                    best = take
            table[i][c] = best
    # reconstruct one optimal solution (prefer taking when it ties)
    chosen: list[int] = []
    path: list[tuple[int, int]] = [(n, C)]
    i, c = n, C
    while i > 0:
        w_i = int(items[i - 1]["weight"])
        v_i = int(items[i - 1]["value"])
        if w_i <= c and table[i][c] == v_i + table[i - 1][c - w_i]:
            chosen.append(i - 1)
            c -= w_i
            i -= 1
        else:
            i -= 1
        path.append((i, c))
    chosen_rev = list(reversed(chosen))
    weight_used = sum(int(items[j]["weight"]) for j in chosen_rev)
    return {
        "table": table,
        "value": table[n][C],
        "weight_used": weight_used,
        "chosen": chosen_rev,
        "path": path,
        "states": (n + 1) * (C + 1),
        "subsets": 2**n if n < 63 else None,
        "capacity": C,
        "n": n,
    }


# ---------------------------------------------------------------------------
# Coin change: greedy versus optimal DP
# ---------------------------------------------------------------------------

def greedy_change(coins: list[int], amount: int) -> dict:
    remaining = int(amount)
    used: list[int] = []
    for coin in sorted((c for c in coins if c > 0), reverse=True):
        while remaining >= coin:
            used.append(coin)
            remaining -= coin
    if remaining != 0:
        return {"possible": False, "coins": used, "count": None, "remaining": remaining}
    return {"possible": True, "coins": used, "count": len(used), "remaining": 0}


def coin_dp(coins: list[int], max_amount: int) -> tuple[list[float], list[int | None]]:
    INF = float("inf")
    clean = sorted({int(c) for c in coins if int(c) > 0})
    dp: list[float] = [INF] * (max_amount + 1)
    choice: list[int | None] = [None] * (max_amount + 1)
    dp[0] = 0
    for a in range(1, max_amount + 1):
        for coin in clean:
            if coin <= a and dp[a - coin] + 1 < dp[a]:
                dp[a] = dp[a - coin] + 1
                choice[a] = coin
    return dp, choice


def optimal_change(coins: list[int], amount: int) -> dict:
    amount = int(amount)
    dp, choice = coin_dp(coins, amount)
    if math.isinf(dp[amount]):
        return {"possible": False, "coins": [], "count": None, "dp": dp}
    used: list[int] = []
    a = amount
    while a > 0 and choice[a] is not None:
        coin = int(choice[a])  # type: ignore[arg-type]
        used.append(coin)
        a -= coin
    return {"possible": True, "coins": used, "count": len(used), "dp": dp}


@lru_cache(maxsize=64)
def _coin_cache(coins_tuple: tuple[int, ...], amount: int) -> tuple[tuple, tuple]:
    dp, _ = coin_dp(list(coins_tuple), amount)
    return tuple(dp), tuple(optimal_change(list(coins_tuple), amount)["coins"])


def solve_coins(coins: list[int], amount: int, canonical_limit: int = 200) -> dict:
    clean = sorted({int(c) for c in coins if int(c) > 0})
    if not clean:
        clean = [1]
    greedy = greedy_change(clean, amount)
    optimal = optimal_change(clean, amount)
    # full optimal curve up to canonical_limit, computed once
    limit = max(canonical_limit, amount)
    dp_limit, _ = coin_dp(clean, limit)
    counterexample: int | None = None
    for a in range(1, canonical_limit + 1):
        g = greedy_change(clean, a)
        if not math.isinf(dp_limit[a]):
            opt_count = int(dp_limit[a])
            if (not g["possible"]) or g["count"] != opt_count:
                counterexample = a
                break
    curve = optimal_change(clean, amount)["dp"]
    return {
        "coins": clean,
        "amount": amount,
        "greedy": greedy,
        "optimal": optimal,
        "equal": (
            greedy["possible"]
            and optimal["possible"]
            and greedy["count"] == optimal["count"]
        ),
        "counterexample": counterexample,
        "canonical_limit": canonical_limit,
        "curve": curve,
        "dp_limit": dp_limit,
    }


# ---------------------------------------------------------------------------
# N-Queens (backtracking)
# ---------------------------------------------------------------------------

def solve_nqueens(n: int) -> dict:
    n = int(n)
    solutions: list[tuple[int, ...]] = []
    placement = [-1] * n
    cols: set[int] = set()
    diag1: set[int] = set()  # row - col
    diag2: set[int] = set()  # row + col
    stats = {"nodes": 0, "tried": 0, "pruned": 0, "solutions": 0}

    def backtrack(row: int) -> None:
        stats["nodes"] += 1
        if row == n:
            solutions.append(tuple(placement))
            stats["solutions"] += 1
            return
        for col in range(n):
            stats["tried"] += 1
            if col in cols or (row - col) in diag1 or (row + col) in diag2:
                stats["pruned"] += 1
                continue
            cols.add(col)
            diag1.add(row - col)
            diag2.add(row + col)
            placement[row] = col
            backtrack(row + 1)
            placement[row] = -1
            cols.remove(col)
            diag1.remove(row - col)
            diag2.remove(row + col)

    backtrack(0)
    return {"n": n, "solutions": solutions, "stats": stats}


@lru_cache(maxsize=16)
def nqueens_counts(max_n: int) -> dict[int, int]:
    return {n: len(solve_nqueens(n)["solutions"]) for n in range(4, max_n + 1)}
