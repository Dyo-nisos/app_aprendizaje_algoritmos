"""Exact string matching: naive, KMP, Rabin-Karp and Boyer-Moore (bad character)."""

from __future__ import annotations

ALGORITHM_LABELS = {
    "naive": "Naive (fuerza bruta)",
    "kmp": "KMP",
    "rabin_karp": "Rabin-Karp",
    "boyer_moore": "Boyer-Moore",
}

RK_BASE = 257
RK_MOD = 1_000_000_007


def prefix_function(pattern: str) -> list[int]:
    """KMP prefix function: pi[i] = longest proper prefix of P[:i+1] that is also a suffix."""
    m = len(pattern)
    pi = [0] * m
    for i in range(1, m):
        j = pi[i - 1]
        while j > 0 and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi


def _empty_result() -> dict:
    return {"matches": [], "steps": [], "comparisons": 0, "alignments": 0}


def naive_search(text: str, pattern: str) -> dict:
    n, m = len(text), len(pattern)
    if m == 0:
        return _empty_result()
    result = _empty_result()
    for s in range(0, n - m + 1):
        compared: list[int] = []
        j = 0
        while j < m:
            result["comparisons"] += 1
            compared.append(s + j)
            if text[s + j] != pattern[j]:
                break
            j += 1
        match = j == m
        if match:
            result["matches"].append(s)
        message = (
            f"Intento en {s}: coinciden los {m} caracteres. ¡Match!"
            if match
            else f"Intento en {s}: falla en '{pattern[j]}' (posición {s + j}). Avanzo 1."
        )
        result["steps"].append(
            {
                "start": s,
                "compared": compared,
                "match": match,
                "mismatch_at": None if match else s + j,
                "shift": 1,
                "message": message,
            }
        )
        result["alignments"] += 1
    return result


def kmp_search(text: str, pattern: str) -> dict:
    n, m = len(text), len(pattern)
    if m == 0:
        return _empty_result()
    pi = prefix_function(pattern)
    result = _empty_result()
    result["pi"] = pi
    i = 0
    j = 0
    start = 0
    compared: list[int] = []
    while i < n:
        if text[i] == pattern[j]:
            result["comparisons"] += 1
            compared.append(i)
            i += 1
            j += 1
            if j == m:
                result["matches"].append(start)
                j_new = pi[m - 1]
                next_start = i - j_new
                shift = next_start - start
                result["steps"].append(
                    {
                        "start": start,
                        "compared": list(compared),
                        "match": True,
                        "mismatch_at": None,
                        "shift": shift,
                        "message": f"Intento en {start}: coinciden los {m} caracteres. ¡Match! Reutilizo π[{m - 1}]={j_new} y sigo en {next_start}.",
                    }
                )
                result["alignments"] += 1
                j = j_new
                start = next_start
                compared = []
        else:
            result["comparisons"] += 1
            compared.append(i)
            if j > 0:
                j_new = pi[j - 1]
                next_start = i - j_new
                shift = next_start - start
                result["steps"].append(
                    {
                        "start": start,
                        "compared": list(compared),
                        "match": False,
                        "mismatch_at": i,
                        "shift": shift,
                        "message": f"Falla en j={j}: reutilizo π[{j - 1}]={j_new} y salto a {next_start}. El texto no retrocede.",
                    }
                )
                result["alignments"] += 1
                j = j_new
                start = next_start
                compared = []
            else:
                next_start = i + 1
                result["steps"].append(
                    {
                        "start": start,
                        "compared": list(compared),
                        "match": False,
                        "mismatch_at": i,
                        "shift": 1,
                        "message": f"Falla con j=0: no hay prefijo que reutilizar, avanzo a {next_start}.",
                    }
                )
                result["alignments"] += 1
                i += 1
                start = next_start
                compared = []
    return result


def _rk_hash(segment: str, base: int = RK_BASE, mod: int = RK_MOD) -> int:
    h = 0
    for ch in segment:
        h = (h * base + ord(ch)) % mod
    return h


def rabin_karp_search(text: str, pattern: str, base: int = RK_BASE, mod: int = RK_MOD) -> dict:
    n, m = len(text), len(pattern)
    if m == 0:
        return _empty_result()
    result = _empty_result()
    if m > n:
        return result
    pattern_hash = _rk_hash(pattern, base, mod)
    window_hash = _rk_hash(text[:m], base, mod)
    high = pow(base, m - 1, mod)
    for s in range(0, n - m + 1):
        if window_hash == pattern_hash:
            compared: list[int] = []
            j = 0
            while j < m:
                result["comparisons"] += 1
                compared.append(s + j)
                if text[s + j] != pattern[j]:
                    break
                j += 1
            match = j == m
            if match:
                result["matches"].append(s)
                message = f"Hash coincide ({window_hash}) y los {m} caracteres también. ¡Match!"
            elif j == 0:
                message = f"Hash coincide ({window_hash}) pero el primer carácter difiere: colisión resuelta comparando."
            else:
                message = f"Hash coincide ({window_hash}) pero falla en '{pattern[j]}' (posición {s + j}): colisión resuelta."
            result["steps"].append(
                {
                    "start": s,
                    "compared": compared,
                    "match": match,
                    "mismatch_at": None if match else s + j,
                    "shift": 1,
                    "hash": window_hash,
                    "message": message,
                }
            )
        else:
            result["steps"].append(
                {
                    "start": s,
                    "compared": [],
                    "match": False,
                    "mismatch_at": None,
                    "shift": 1,
                    "hash": window_hash,
                    "message": f"Hash de la ventana {window_hash} ≠ hash del patrón {pattern_hash}: descarto sin comparar caracteres.",
                }
            )
        result["alignments"] += 1
        if s < n - m:
            window_hash = (base * (window_hash - ord(text[s]) * high) + ord(text[s + m])) % mod
    return result


def boyer_moore_search(text: str, pattern: str) -> dict:
    n, m = len(text), len(pattern)
    if m == 0:
        return _empty_result()
    result = _empty_result()
    last: dict[str, int] = {}
    for j, ch in enumerate(pattern):
        last[ch] = j
    s = 0
    while s <= n - m:
        compared: list[int] = []
        j = m - 1
        while j >= 0:
            result["comparisons"] += 1
            compared.append(s + j)
            if text[s + j] != pattern[j]:
                break
            j -= 1
        if j < 0:
            result["matches"].append(s)
            result["steps"].append(
                {
                    "start": s,
                    "compared": compared,
                    "match": True,
                    "mismatch_at": None,
                    "shift": 1,
                    "message": f"Intento en {s}: coinciden los {m} caracteres comparando desde el final. ¡Match! Avanzo 1 para buscar solapamientos.",
                }
            )
            shift = 1
        else:
            mismatch_index = s + j
            bad_char = text[mismatch_index]
            k = last.get(bad_char, -1)
            shift = max(1, j - k)
            k_label = str(k) if k >= 0 else "ninguna"
            result["steps"].append(
                {
                    "start": s,
                    "compared": compared,
                    "match": False,
                    "mismatch_at": mismatch_index,
                    "shift": shift,
                    "message": f"Comparo desde el final: falla '{bad_char}' en j={j}. Última aparición en el patrón: {k_label} → salto {shift}.",
                }
            )
        result["alignments"] += 1
        s += shift
    return result


SEARCH_FUNCTIONS = {
    "naive": naive_search,
    "kmp": kmp_search,
    "rabin_karp": rabin_karp_search,
    "boyer_moore": boyer_moore_search,
}


def run_all_searches(text: str, pattern: str) -> dict[str, dict]:
    return {name: fn(text, pattern) for name, fn in SEARCH_FUNCTIONS.items()}


def highlight_matches_html(text: str, matches: list[int], m: int) -> str:
    """HTML-safe text with every occurrence of the pattern highlighted (overlaps included)."""
    import html as _html

    if not text:
        return '<span class="small-muted">(texto vacío)</span>'
    covered = [False] * len(text)
    for start in matches:
        for pos in range(start, min(start + m, len(text))):
            covered[pos] = True
    parts: list[str] = []
    i = 0
    while i < len(text):
        j = i
        flag = covered[i]
        while j < len(text) and covered[j] == flag:
            j += 1
        chunk = _html.escape(text[i:j])
        if flag:
            parts.append(f"<mark>{chunk}</mark>")
        else:
            parts.append(chunk)
        i = j
    return "".join(parts)


def alignment_html(text: str, pattern: str, step: dict) -> str:
    """Return the two-row alignment view as HTML (text row and pattern row)."""
    import html as _html

    start = step["start"]
    compared = set(step.get("compared", []))
    mismatch_at = step.get("mismatch_at")
    match = bool(step.get("match"))
    n = len(text)
    m = len(pattern)

    def cls_for_text(idx: int) -> str:
        in_window = start <= idx < start + m
        if idx in compared:
            if idx == mismatch_at:
                return "mismatch"
            if match:
                return "match"
            # a compared character that matched before the mismatch
            if text[idx] == pattern[idx - start]:
                return "match"
            return "mismatch"
        if in_window:
            return "win"
        return ""

    def cls_for_pattern(j: int) -> str:
        idx = start + j
        if idx in compared:
            if idx == mismatch_at:
                return "mismatch"
            return "match" if match or text[idx] == pattern[j] else "mismatch"
        return "win"

    padded_len = max(n, start + m)
    text_cells = "".join(
        f'<span class="align-cell {cls_for_text(i)}">{_html.escape(ch) if ch != " " else "&nbsp;"}</span>'
        if i < n
        else '<span class="align-cell blank"></span>'
        for i, ch in enumerate(text.ljust(padded_len))
    )
    pattern_cells = ""
    for j in range(start):
        pattern_cells += '<span class="align-cell blank"></span>'
    for j, ch in enumerate(pattern):
        pattern_cells += f'<span class="align-cell {cls_for_pattern(j)}">{_html.escape(ch) if ch != " " else "&nbsp;"}</span>'
    return (
        '<div class="align-wrap">'
        f'<div class="align-row"><span class="align-gutter">texto</span>{text_cells}</div>'
        f'<div class="align-row"><span class="align-gutter">patrón</span>{pattern_cells}</div>'
        "</div>"
    )
