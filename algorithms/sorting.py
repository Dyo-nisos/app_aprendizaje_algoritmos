"""Sorting step generators, comparison counters and search traces."""

from __future__ import annotations

import math
import random
from typing import Any

from core.theme import SERIES


def snap(
    arr: list[int],
    *,
    compare: list[int] | None = None,
    special: list[int] | None = None,
    sorted_idx: list[int] | set[int] | None = None,
    comps: int = 0,
    moves: int = 0,
    msg: str = "",
) -> dict[str, Any]:
    return {
        "arr": list(arr),
        "compare": list(compare or []),
        "special": list(special or []),
        "sorted": sorted(set(sorted_idx or [])),
        "comps": comps,
        "moves": moves,
        "msg": msg,
    }


# ---------------------------------------------------------------------------
# Step-by-step generators
# ---------------------------------------------------------------------------

def _bubble_steps(values: list[int]) -> list[dict]:
    arr = list(values)
    n = len(arr)
    comps = moves = 0
    fixed: set[int] = set()
    steps = [snap(arr, msg="Estado inicial: a ordenar de menor a mayor.")]
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            comps += 1
            steps.append(snap(arr, compare=[j, j + 1], sorted_idx=fixed, comps=comps, moves=moves,
                              msg=f"Comparo {arr[j]} y {arr[j + 1]}."))
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                moves += 2
                steps.append(snap(arr, special=[j, j + 1], sorted_idx=fixed, comps=comps, moves=moves,
                                  msg=f"{arr[j]} > {arr[j + 1]}: los intercambio."))
                swapped = True
        fixed.add(n - 1 - i)
        steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves,
                          msg=f"{arr[n - 1 - i]} queda fijo en la posición {n - 1 - i}."))
        if not swapped:
            fixed = set(range(n))
            steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves,
                              msg="No hubo intercambios: el arreglo ya estaba ordenado."))
            break
    fixed = set(range(n))
    steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves, msg="Listo: arreglo ordenado."))
    return steps


def _selection_steps(values: list[int]) -> list[dict]:
    arr = list(values)
    n = len(arr)
    comps = moves = 0
    fixed: set[int] = set()
    steps = [snap(arr, msg="Estado inicial: en cada pasada busco el mínimo del resto.")]
    for i in range(n):
        min_i = i
        for j in range(i + 1, n):
            comps += 1
            steps.append(snap(arr, compare=[min_i, j], sorted_idx=fixed, comps=comps, moves=moves,
                              msg=f"Busco el mínimo: comparo {arr[min_i]} con {arr[j]}."))
            if arr[j] < arr[min_i]:
                min_i = j
                steps.append(snap(arr, special=[min_i], sorted_idx=fixed, comps=comps, moves=moves,
                                  msg=f"Nuevo mínimo provisional: {arr[min_i]} (posición {min_i})."))
        if min_i != i:
            arr[i], arr[min_i] = arr[min_i], arr[i]
            moves += 2
            steps.append(snap(arr, special=[i, min_i], sorted_idx=fixed, comps=comps, moves=moves,
                              msg=f"Intercambio {arr[min_i]} por {arr[i]} para llevar el mínimo a la posición {i}."))
        fixed.add(i)
        steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves,
                          msg=f"{arr[i]} queda en su lugar."))
    fixed = set(range(n))
    steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves, msg="Listo: arreglo ordenado."))
    return steps


def _insertion_steps(values: list[int]) -> list[dict]:
    arr = list(values)
    n = len(arr)
    comps = moves = 0
    fixed: set[int] = set()
    steps = [snap(arr, msg="Estado inicial: el prefijo ordenado empieza en el primer elemento.")]
    if n:
        fixed = {0}
    for i in range(1, n):
        key = arr[i]
        j = i - 1
        steps.append(snap(arr, special=[i], sorted_idx=fixed, comps=comps, moves=moves,
                          msg=f"Tomo {key} como clave y lo inserto en el prefijo ordenado."))
        while j >= 0:
            comps += 1
            steps.append(snap(arr, compare=[j], special=[j + 1], sorted_idx=fixed, comps=comps, moves=moves,
                              msg=f"Comparo la clave {key} con {arr[j]}."))
            if arr[j] > key:
                arr[j + 1] = arr[j]
                moves += 1
                j -= 1
                steps.append(snap(arr, special=[j + 1], sorted_idx=fixed, comps=comps, moves=moves,
                                  msg=f"{arr[j + 1]} es mayor que {key}: lo desplazo a la derecha."))
            else:
                break
        arr[j + 1] = key
        moves += 1
        fixed = set(range(i + 1))
        steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves,
                          msg=f"Coloco {key} en la posición {j + 1}; el prefijo 0..{i} queda ordenado."))
    fixed = set(range(n))
    steps.append(snap(arr, sorted_idx=fixed, comps=comps, moves=moves, msg="Listo: arreglo ordenado."))
    return steps


def _merge_steps(values: list[int]) -> list[dict]:
    arr = list(values)
    n = len(arr)
    counts = {"comps": 0, "moves": 0}
    steps = [snap(arr, msg="Estado inicial: divido y luego fusiono segmentos ordenados.")]

    def merge(lo: int, mid: int, hi: int) -> None:
        left = arr[lo:mid]
        right = arr[mid:hi]
        i = j = 0
        k = lo
        active = list(range(lo, hi))
        while i < len(left) and j < len(right):
            counts["comps"] += 1
            steps.append(snap(arr, compare=active, special=[k], comps=counts["comps"], moves=counts["moves"],
                              msg=f"Fusiono [{lo}..{hi - 1}]: comparo {left[i]} y {right[j]}."))
            if left[i] <= right[j]:
                arr[k] = left[i]
                i += 1
            else:
                arr[k] = right[j]
                j += 1
            counts["moves"] += 1
            k += 1
        while i < len(left):
            arr[k] = left[i]
            i += 1
            counts["moves"] += 1
            k += 1
            steps.append(snap(arr, compare=active, special=[k - 1], comps=counts["comps"], moves=counts["moves"],
                              msg=f"Copio el resto izquierdo: {arr[k - 1]}."))
        while j < len(right):
            arr[k] = right[j]
            j += 1
            counts["moves"] += 1
            k += 1
            steps.append(snap(arr, compare=active, special=[k - 1], comps=counts["comps"], moves=counts["moves"],
                              msg=f"Copio el resto derecho: {arr[k - 1]}."))
        steps.append(snap(arr, sorted_idx=list(range(lo, hi)), comps=counts["comps"], moves=counts["moves"],
                          msg=f"Segmento [{lo}..{hi - 1}] fusionado: {arr[lo:hi]}."))

    def merge_sort(lo: int, hi: int) -> None:
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        merge_sort(lo, mid)
        merge_sort(mid, hi)
        merge(lo, mid, hi)

    merge_sort(0, n)
    fixed = set(range(n))
    steps.append(snap(arr, sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                      msg="Listo: arreglo ordenado."))
    return steps


def _quick_steps(values: list[int]) -> list[dict]:
    arr = list(values)
    n = len(arr)
    counts = {"comps": 0, "moves": 0}
    fixed: set[int] = set()
    steps = [snap(arr, msg="Estado inicial: quicksort con partición de Lomuto y pivote al final.")]

    def qs(lo: int, hi: int) -> None:
        if lo > hi:
            return
        if lo == hi:
            fixed.add(lo)
            steps.append(snap(arr, sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                              msg=f"El segmento de un elemento [{arr[lo]}] ya está ordenado."))
            return
        pivot = arr[hi]
        steps.append(snap(arr, special=[hi], sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                          msg=f"Particiono [{lo}..{hi}] con pivote {pivot} (posición {hi})."))
        i = lo
        for j in range(lo, hi):
            counts["comps"] += 1
            steps.append(snap(arr, compare=[j], special=[hi], sorted_idx=fixed, comps=counts["comps"],
                              moves=counts["moves"], msg=f"Comparo {arr[j]} con el pivote {pivot}."))
            if arr[j] <= pivot:
                if i != j:
                    arr[i], arr[j] = arr[j], arr[i]
                    counts["moves"] += 2
                    steps.append(snap(arr, special=[i, j, hi], sorted_idx=fixed, comps=counts["comps"],
                                      moves=counts["moves"],
                                      msg=f"{arr[j]} ≤ {pivot}: lo mando a la zona ≤ pivote (posición {i})."))
                i += 1
        if i != hi:
            arr[i], arr[hi] = arr[hi], arr[i]
            counts["moves"] += 2
        fixed.add(i)
        steps.append(snap(arr, sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                          msg=f"El pivote {pivot} queda en su posición final {i}. A resolver: [{lo}..{i - 1}] y [{i + 1}..{hi}]."))
        qs(lo, i - 1)
        qs(i + 1, hi)

    qs(0, n - 1)
    fixed = set(range(n))
    steps.append(snap(arr, sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                      msg="Listo: arreglo ordenado."))
    return steps


def _heap_steps(values: list[int]) -> list[dict]:
    arr = list(values)
    n = len(arr)
    counts = {"comps": 0, "moves": 0}
    fixed: set[int] = set()
    steps = [snap(arr, msg="Estado inicial: primero construyo un max-heap.")]

    def sift_down(root: int, end: int) -> None:
        while 2 * root + 1 <= end:
            child = 2 * root + 1
            if child + 1 <= end:
                counts["comps"] += 1
                steps.append(snap(arr, compare=[child, child + 1], sorted_idx=fixed, comps=counts["comps"],
                                  moves=counts["moves"],
                                  msg=f"Comparo los hijos {arr[child]} y {arr[child + 1]} para quedarme con el mayor."))
                if arr[child + 1] > arr[child]:
                    child += 1
            counts["comps"] += 1
            steps.append(snap(arr, compare=[root, child], sorted_idx=fixed, comps=counts["comps"],
                              moves=counts["moves"],
                              msg=f"Comparo el padre {arr[root]} con su hijo mayor {arr[child]}."))
            if arr[root] < arr[child]:
                arr[root], arr[child] = arr[child], arr[root]
                counts["moves"] += 2
                steps.append(snap(arr, special=[root, child], sorted_idx=fixed, comps=counts["comps"],
                                  moves=counts["moves"],
                                  msg=f"El hijo es mayor: intercambio {arr[child]} y {arr[root]} y sigo bajando."))
                root = child
            else:
                break

    for start in range(n // 2 - 1, -1, -1):
        sift_down(start, n - 1)
    steps.append(snap(arr, sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                      msg=f"Max-heap construido: {arr}."))
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        counts["moves"] += 2
        fixed.add(end)
        steps.append(snap(arr, special=[0, end], sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                          msg=f"Extraigo el máximo {arr[end]} y lo fijo en la posición {end}."))
        sift_down(0, end - 1)
    fixed = set(range(n))
    steps.append(snap(arr, sorted_idx=fixed, comps=counts["comps"], moves=counts["moves"],
                      msg="Listo: arreglo ordenado."))
    return steps


STEP_GENERATORS = {
    "bubble": _bubble_steps,
    "selection": _selection_steps,
    "insertion": _insertion_steps,
    "merge": _merge_steps,
    "quick": _quick_steps,
    "heap": _heap_steps,
}

SORT_INFO = {
    "bubble": {
        "label": "Burbuja (optimizado)",
        "best": "O(n)", "average": "O(n²)", "worst": "O(n²)", "space": "O(1)", "stable": "Sí",
        "idea": "Compara vecinos e intercambia si están fuera de orden. Si una pasada no intercambia nada, corta: por eso es O(n) en datos ya ordenados.",
        "color": SERIES[1],
    },
    "selection": {
        "label": "Selección",
        "best": "O(n²)", "average": "O(n²)", "worst": "O(n²)", "space": "O(1)", "stable": "No",
        "idea": "En cada pasada busca el mínimo del resto y lo pone al inicio. Hace pocos intercambios, pero siempre compara Θ(n²).",
        "color": SERIES[2],
    },
    "insertion": {
        "label": "Inserción",
        "best": "O(n)", "average": "O(n²)", "worst": "O(n²)", "space": "O(1)", "stable": "Sí",
        "idea": "Toma cada elemento y lo inserta en el prefijo ya ordenado, desplazando a los mayores. Muy bueno para n chico o datos casi ordenados.",
        "color": SERIES[3],
    },
    "merge": {
        "label": "Merge sort",
        "best": "O(n log n)", "average": "O(n log n)", "worst": "O(n log n)", "space": "O(n)", "stable": "Sí",
        "idea": "Divide el arreglo en mitades, ordena cada mitad y las fusiona en tiempo lineal. Garantiza O(n log n) en todos los casos, a costa de memoria auxiliar.",
        "color": SERIES[0],
    },
    "quick": {
        "label": "Quick sort (Lomuto)",
        "best": "O(n log n)", "average": "O(n log n)", "worst": "O(n²)", "space": "O(log n)", "stable": "No",
        "idea": "Elige un pivote, particiona los menores a la izquierda y los mayores a la derecha, y recursa. Muy rápido en promedio; con pivote al final se degrada en datos ordenados.",
        "color": SERIES[4],
    },
    "heap": {
        "label": "Heap sort",
        "best": "O(n log n)", "average": "O(n log n)", "worst": "O(n log n)", "space": "O(1)", "stable": "No",
        "idea": "Construye un max-heap, extrae el máximo repetidamente y lo manda al final. O(n log n) garantizado y en el lugar.",
        "color": SERIES[5],
    },
}


def sort_steps(algorithm: str, values: list[int]) -> list[dict]:
    steps = STEP_GENERATORS[algorithm](values)
    # Always finish with the sorted array, even if the input had duplicates or length 1.
    final = steps[-1]
    if final["arr"] != sorted(values) or len(final["sorted"]) != len(values):
        steps.append(snap(sorted(values), sorted_idx=list(range(len(values))),
                          comps=final["comps"], moves=final["moves"], msg="Listo: arreglo ordenado."))
    return steps


# ---------------------------------------------------------------------------
# Comparison / move counters for the benchmark
# ---------------------------------------------------------------------------

def _count_bubble(values: list[int]) -> tuple[int, int]:
    arr = list(values)
    n = len(arr)
    comps = moves = 0
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            comps += 1
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                moves += 2
                swapped = True
        if not swapped:
            break
    return comps, moves


def _count_selection(values: list[int]) -> tuple[int, int]:
    arr = list(values)
    n = len(arr)
    comps = moves = 0
    for i in range(n):
        m = i
        for j in range(i + 1, n):
            comps += 1
            if arr[j] < arr[m]:
                m = j
        if m != i:
            arr[i], arr[m] = arr[m], arr[i]
            moves += 2
    return comps, moves


def _count_insertion(values: list[int]) -> tuple[int, int]:
    arr = list(values)
    comps = moves = 0
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0:
            comps += 1
            if arr[j] > key:
                arr[j + 1] = arr[j]
                moves += 1
                j -= 1
            else:
                break
        arr[j + 1] = key
        moves += 1
    return comps, moves


def _count_merge(values: list[int]) -> tuple[int, int]:
    arr = list(values)
    counts = {"c": 0, "m": 0}

    def sort(lo: int, hi: int) -> None:
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        sort(lo, mid)
        sort(mid, hi)
        left = arr[lo:mid]
        right = arr[mid:hi]
        i = j = 0
        k = lo
        while i < len(left) and j < len(right):
            counts["c"] += 1
            if left[i] <= right[j]:
                arr[k] = left[i]
                i += 1
            else:
                arr[k] = right[j]
                j += 1
            counts["m"] += 1
            k += 1
        while i < len(left):
            arr[k] = left[i]
            i += 1
            k += 1
            counts["m"] += 1
        while j < len(right):
            arr[k] = right[j]
            j += 1
            k += 1
            counts["m"] += 1

    sort(0, len(arr))
    return counts["c"], counts["m"]


def _count_quick(values: list[int]) -> tuple[int, int]:
    arr = list(values)
    counts = {"c": 0, "m": 0}

    def qs(lo: int, hi: int) -> None:
        if lo >= hi:
            return
        pivot = arr[hi]
        i = lo
        for j in range(lo, hi):
            counts["c"] += 1
            if arr[j] <= pivot:
                if i != j:
                    arr[i], arr[j] = arr[j], arr[i]
                    counts["m"] += 2
                i += 1
        if i != hi:
            arr[i], arr[hi] = arr[hi], arr[i]
            counts["m"] += 2
        qs(lo, i - 1)
        qs(i + 1, hi)

    qs(0, len(arr) - 1)
    return counts["c"], counts["m"]


def _count_heap(values: list[int]) -> tuple[int, int]:
    arr = list(values)
    n = len(arr)
    counts = {"c": 0, "m": 0}

    def sift(root: int, end: int) -> None:
        while 2 * root + 1 <= end:
            child = 2 * root + 1
            if child + 1 <= end:
                counts["c"] += 1
                if arr[child + 1] > arr[child]:
                    child += 1
            counts["c"] += 1
            if arr[root] < arr[child]:
                arr[root], arr[child] = arr[child], arr[root]
                counts["m"] += 2
                root = child
            else:
                break

    for start in range(n // 2 - 1, -1, -1):
        sift(start, n - 1)
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        counts["m"] += 2
        sift(0, end - 1)
    return counts["c"], counts["m"]


COUNT_FUNCTIONS = {
    "bubble": _count_bubble,
    "selection": _count_selection,
    "insertion": _count_insertion,
    "merge": _count_merge,
    "quick": _count_quick,
    "heap": _count_heap,
}


def benchmark_data(pattern: str, sizes: tuple[int, ...] = (8, 16, 32, 64, 128, 256), seed: int = 7) -> list[dict]:
    """Deterministic input patterns and comparison/move counts per algorithm."""
    rng = random.Random(seed)
    rows: list[dict] = []
    for n in sizes:
        if pattern == "random":
            data = [rng.randint(1, 10 * n + 1) for _ in range(n)]
        elif pattern == "sorted":
            data = list(range(1, n + 1))
        elif pattern == "reversed":
            data = list(range(n, 0, -1))
        elif pattern == "almost":
            data = list(range(1, n + 1))
            for _ in range(max(1, n // 10)):
                idx = rng.randrange(0, n - 1)
                if data[idx] < data[idx + 1]:
                    data[idx], data[idx + 1] = data[idx + 1], data[idx]
        else:
            raise ValueError(pattern)
        for algo, fn in COUNT_FUNCTIONS.items():
            comps, moves = fn(data)
            rows.append({"algo": algo, "label": SORT_INFO[algo]["label"], "n": n, "comparisons": comps, "moves": moves})
    return rows


# ---------------------------------------------------------------------------
# Linear and binary search traces
# ---------------------------------------------------------------------------

def linear_search_steps(arr: list[int], target: int) -> dict:
    steps: list[dict] = []
    checked: list[int] = []
    comps = 0
    for i, value in enumerate(arr):
        comps += 1
        found = value == target
        steps.append({"index": i, "checked": list(checked), "found": found, "low": 0, "high": len(arr) - 1,
                      "msg": f"Comparo objetivo {target} con {value} (posición {i})." + (" ¡Encontrado!" if found else " No coincide.")})
        if found:
            return {"steps": steps, "index": i, "comparisons": comps}
        checked.append(i)
    steps.append({"index": None, "checked": list(checked), "found": False, "low": 0, "high": len(arr) - 1,
                  "msg": f"Recorrí todo el arreglo y {target} no está."})
    return {"steps": steps, "index": None, "comparisons": comps}


def binary_search_steps(arr: list[int], target: int) -> dict:
    lo, hi = 0, len(arr) - 1
    steps: list[dict] = []
    comps = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        comps += 1
        found = arr[mid] == target
        if found:
            msg = f"El centro del intervalo es {arr[mid]} (posición {mid}): ¡encontrado!"
        elif arr[mid] < target:
            msg = f"El centro es {arr[mid]} < {target}: descarto la mitad izquierda."
        else:
            msg = f"El centro es {arr[mid]} > {target}: descarto la mitad derecha."
        steps.append({"index": mid, "checked": [], "found": found, "low": lo, "high": hi, "msg": msg})
        if found:
            return {"steps": steps, "index": mid, "comparisons": comps}
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    steps.append({"index": None, "checked": [], "found": False, "low": lo, "high": hi,
                  "msg": f"El intervalo quedó vacío: {target} no está en el arreglo."})
    return {"steps": steps, "index": None, "comparisons": comps}


def make_search_array(n: int, seed: int | None = None) -> list[int]:
    rng = random.Random(seed if seed is not None else 1000 + n)
    pool = list(range(2, 4 * n + 20, 2))
    return sorted(rng.sample(pool, min(n, len(pool))))


def comparisons_for_search(arr: list[int], target: int) -> tuple[int, int]:
    lin = linear_search_steps(arr, target)["comparisons"]
    bin_ = binary_search_steps(arr, target)["comparisons"]
    return lin, bin_
