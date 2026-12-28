"""Acuerdo entre docentes al validar el corpus (α de Krippendorff, nivel nominal).

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/acuerdo_krippendorff.py resultados/plantilla_validacion_corpus.csv

Entrada: CSV con una fila por valoración y las columnas
    validador, texto_id, elemento_id, tipo_elemento, valoracion[, comentario]
donde 'valoracion' es la categoría elegida por el docente en el formulario de validación:
    correcto | corregir | eliminar
(también se aceptan 1/0 o cualquier otra categoría nominal).

Salida: α global y α por texto, número de unidades valoradas y número de docentes.
Un elemento (concepto o relación) es una "unidad"; cada docente es un "codificador".
Las unidades valoradas por un solo docente no aportan información y se ignoran.

Fórmula (Krippendorff, datos nominales): α = 1 - D_o / D_e, con
    D_o = (1/n) Σ_c Σ_k≠c o_ck      (desacuerdo observado, matriz de coincidencias o)
    D_e = (1/(n(n-1))) Σ_c Σ_k≠c n_c n_k   (desacuerdo esperado)
"""

import csv
import sys
from collections import Counter, defaultdict
from itertools import permutations


def alpha_nominal(unidades: list[list]) -> float | None:
    """unidades: lista de listas con los valores de cada codificador (None = sin valorar)."""
    coincidencias = Counter()
    for valores in unidades:
        vals = [v for v in valores if v is not None and v != ""]
        m = len(vals)
        if m < 2:
            continue
        for a, b in permutations(range(m), 2):
            coincidencias[(vals[a], vals[b])] += 1 / (m - 1)
    n_c = Counter()
    for (c, _k), peso in coincidencias.items():
        n_c[c] += peso
    n = sum(n_c.values())
    if n <= 1:
        return None
    d_o = sum(p for (c, k), p in coincidencias.items() if c != k) / n
    d_e = sum(n_c[c] * n_c[k] for c in n_c for k in n_c if c != k) / (n * (n - 1))
    if d_e == 0:
        return 1.0  # todos los docentes usaron siempre la misma categoría
    return 1 - d_o / d_e


def acuerdo_porcentual(unidades: list[list]) -> float | None:
    """Proporción de pares de docentes que eligen la misma categoría en el mismo elemento."""
    iguales = total = 0
    for valores in unidades:
        vals = [v for v in valores if v is not None and v != ""]
        for a, b in permutations(range(len(vals)), 2):
            total += 1
            iguales += vals[a] == vals[b]
    return iguales / total if total else None


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    filas = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
    if not filas:
        print("El archivo no contiene valoraciones.")
        return 1
    validadores = sorted({f["validador"] for f in filas})
    por_texto = defaultdict(lambda: defaultdict(dict))
    for f in filas:
        por_texto[f["texto_id"]][f["elemento_id"]][f["validador"]] = f["valoracion"].strip().lower()

    def a_unidades(elementos):
        return [[valores.get(v) for v in validadores] for valores in elementos.values()]

    todas = []
    print(f"Docentes: {len(validadores)} ({', '.join(validadores)})")
    for tid in sorted(por_texto):
        unidades = a_unidades(por_texto[tid])
        todas.extend(unidades)
        a, p = alpha_nominal(unidades), acuerdo_porcentual(unidades)
        print(f"  {tid}: α = {a:.3f} · acuerdo bruto = {p:.1%}  ({len(unidades)} elementos)" if a is not None else f"  {tid}: sin datos suficientes")
    a, p = alpha_nominal(todas), acuerdo_porcentual(todas)
    print(f"α global = {a:.3f} · acuerdo bruto = {p:.1%}  ({len(todas)} elementos)" if a is not None else "α global: sin datos suficientes")
    print("Nota: si casi todas las valoraciones son de una misma categoría, α puede ser bajo aunque el acuerdo bruto sea alto; conviene informar de ambas cifras.")
    print("Referencia habitual (Krippendorff): α ≥ 0,800 fiable; 0,667 ≤ α < 0,800 solo para conclusiones provisionales.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
