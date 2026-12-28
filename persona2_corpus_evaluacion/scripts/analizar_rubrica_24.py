"""Análisis de la revisión interna de los autores sobre los diagramas del experimento de 24 textos.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/analizar_rubrica_24.py

Lee las dos hojas de evaluación de evaluacion_rubrica_24/:
  - Evaluacion_24_textos_Jhon.xlsx   -> columnas del evaluador 1 (Conceptos ... Total evaluador 1)
  - Evaluacion_24_textos_Fabian.xlsx -> columnas del evaluador 2 (Conceptos eval. 2 ... Total evaluador 2)
y, solo sobre los diagramas válidos (los que renderizan, al primer intento o tras la reparación):
  1. calcula el α de Krippendorff ordinal por criterio y para el total, el porcentaje de acuerdo
     exacto y las medias de cada autor;
  2. calcula la media de cada modelo para cada autor y para la media de ambos;
  3. obtiene la puntuación de consenso: media de ambos autores en los criterios con 1 punto de
     diferencia o menos; en los criterios con 2 puntos, la puntuación que acordaron ambos autores
     en reuniones de discusión, leída de evaluacion_rubrica_24/consenso_reuniones.csv;
  4. contrasta la puntuación de consenso con las métricas automáticas (correlación de Spearman);
  5. selecciona los 3 diagramas de cada texto de la Fase 3 por el total de consenso, con
     desempate por fidelidad y, si persiste, al azar con la semilla 2026.

Escribe en resultados/experimento_24/: rubrica_autores.csv, rubrica_acuerdo.csv,
rubrica_modelos.csv, rubrica_desacuerdos.csv, rubrica_consenso.csv y seleccion_fase3.csv.
"""

import csv
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from openpyxl import load_workbook

BASE = Path(__file__).resolve().parent.parent
HOJAS = BASE / "evaluacion_rubrica_24"
ACORDADAS = HOJAS / "consenso_reuniones.csv"
SALIDA = BASE / "resultados/experimento_24"
CRITERIOS = ["conceptos", "relaciones", "fidelidad", "legibilidad"]
FASE3 = {"T12": "mapa_conceptual", "T101": "esquema_jerarquico",
         "T131": "flujo", "T107": "secuencia"}
SEMILLA = 2026


def num(v):
    return None if v in (None, "") else float(v)


def clave(case_id: str) -> str:
    """Los dos libros escriben el Case ID con distinta mayúscula y con '.' o '_' en el modelo."""
    return case_id.lower().replace(".", "_")


def leer(archivo: str, primera_col: int) -> dict:
    hoja = load_workbook(HOJAS / archivo, data_only=True)["Evaluación"]
    filas = {}
    for f in hoja.iter_rows(min_row=7, values_only=True):
        if not f[0]:
            continue
        filas[clave(f[27])] = {
            "case_id": f[27], "modelo": f[0], "texto": f[2], "tipo": f[22], "render": f[6],
            "punt": [num(v) for v in f[primera_col:primera_col + 4]],
        }
    return filas


def alpha_ordinal(pares: list[tuple[float, float]]) -> float:
    """α de Krippendorff ordinal para dos codificadores sin valores perdidos."""
    valores = sorted({v for p in pares for v in p})
    n_c = defaultdict(int)
    o = defaultdict(float)
    for a, b in pares:
        o[(a, b)] += 1
        o[(b, a)] += 1
        n_c[a] += 1
        n_c[b] += 1
    n = sum(n_c.values())

    def delta(c, k):
        i, j = sorted((valores.index(c), valores.index(k)))
        s = sum(n_c[valores[g]] for g in range(i, j + 1)) - (n_c[valores[i]] + n_c[valores[j]]) / 2
        return s ** 2

    d_o = sum(o[(c, k)] * delta(c, k) for c in valores for k in valores) / n
    d_e = sum(n_c[c] * n_c[k] * delta(c, k) for c in valores for k in valores) / (n * (n - 1))
    return 1 - d_o / d_e


def rangos(x):
    orden = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[orden[j + 1]] == x[orden[i]]:
            j += 1
        for k in range(i, j + 1):
            r[orden[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = rangos(x), rangos(y)
    mx, my = mean(rx), mean(ry)
    num_ = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num_ / den


def escribir(nombre, cabecera, filas):
    with open(SALIDA / nombre, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cabecera)
        w.writerows(filas)


def main():
    j = leer("Evaluacion_24_textos_Jhon.xlsx", 8)
    f = leer("Evaluacion_24_textos_Fabian.xlsx", 15)
    assert set(j) == set(f), "Los dos libros no contienen los mismos diagramas"
    validos = [k for k in j if j[k]["render"] != "No renderizó"]
    for k in validos:
        assert None not in j[k]["punt"] and None not in f[k]["punt"], f"Falta una puntuación en {k}"
    SALIDA.mkdir(parents=True, exist_ok=True)

    # Métricas automáticas (hoja del libro de Jhon, copiada del análisis del experimento)
    met = {}
    hoja = load_workbook(HOJAS / "Evaluacion_24_textos_Jhon.xlsx", data_only=True)["Métricas automáticas"]
    for r in hoja.iter_rows(min_row=4, values_only=True):
        if r[0]:
            met[clave(r[0])] = {"cob_conceptos": num(r[8]), "cob_relaciones": num(r[9]),
                                "inventadas": num(r[10])}

    escribir("rubrica_autores.csv",
             ["case_id", "modelo", "texto", "tipo"] + [f"{c}_jhon" for c in CRITERIOS] + ["total_jhon"]
             + [f"{c}_fabian" for c in CRITERIOS] + ["total_fabian", "total_media"],
             [[j[k]["case_id"], j[k]["modelo"], j[k]["texto"], j[k]["tipo"], *j[k]["punt"], sum(j[k]["punt"]),
               *f[k]["punt"], sum(f[k]["punt"]), (sum(j[k]["punt"]) + sum(f[k]["punt"])) / 2]
              for k in validos])

    # 1. Acuerdo
    filas = []
    print(f"Diagramas válidos: {len(validos)}")
    for i, c in enumerate(CRITERIOS + ["total"]):
        if c == "total":
            pares = [(sum(j[k]["punt"]), sum(f[k]["punt"])) for k in validos]
        else:
            pares = [(j[k]["punt"][i], f[k]["punt"][i]) for k in validos]
        a = alpha_ordinal(pares)
        exacto = mean(1.0 if x == y else 0.0 for x, y in pares)
        mj, mf = mean(p[0] for p in pares), mean(p[1] for p in pares)
        filas.append([c, round(a, 3), round(exacto, 3), round(mj, 2), round(mf, 2)])
        print(f"  {c:12s} alpha={a:.3f}  exacto={exacto:.2f}  Jhon={mj:.2f}  Fabian={mf:.2f}")
    escribir("rubrica_acuerdo.csv", ["criterio", "alpha_ordinal", "acuerdo_exacto", "media_jhon", "media_fabian"], filas)

    # 2. Consenso. En los criterios con 1 punto de diferencia o menos, la puntuación de
    # consenso es la media de ambos autores. En los criterios con 2 puntos de diferencia,
    # se usa la puntuación que ambos autores acordaron en reuniones de discusión.
    with ACORDADAS.open(encoding="utf-8") as fh:
        acordadas = {(r["case_id"], r["criterio"]): float(r["puntuacion_acordada"])
                     for r in csv.DictReader(fh)}
    cons = {}
    filas = []
    for k in sorted(validos):
        punt, elegidos = [], []
        for i, c in enumerate(CRITERIOS):
            a_, b_ = j[k]["punt"][i], f[k]["punt"][i]
            if abs(a_ - b_) > 1:
                if (j[k]["case_id"], c) not in acordadas:
                    raise SystemExit(f"Falta la puntuación acordada de {j[k]['case_id']} ({c}) en {ACORDADAS.name}")
                acordada = acordadas[(j[k]["case_id"], c)]
                punt.append(acordada)
                elegidos.append(f"{c}: {acordada:g}")
            else:
                punt.append((a_ + b_) / 2)
        cons[k] = punt
        if elegidos:
            filas.append([j[k]["case_id"], j[k]["modelo"], j[k]["texto"], j[k]["tipo"], *j[k]["punt"],
                          *f[k]["punt"], *punt, sum(punt), "; ".join(elegidos)])
    escribir("rubrica_desacuerdos.csv",
             ["case_id", "modelo", "texto", "tipo"] + [f"{c}_jhon" for c in CRITERIOS]
             + [f"{c}_fabian" for c in CRITERIOS] + [f"{c}_consenso" for c in CRITERIOS]
             + ["total_consenso", "puntuacion_acordada_en_reunion"], filas)
    print(f"  Diagramas con 2 puntos de diferencia en algún criterio: {len(filas)}")
    for r in filas:
        print(f"    {r[0]:58s} J={sum(r[4:8]):.0f} F={sum(r[8:12]):.0f} consenso={r[16]:.1f}  ({r[17]})")
    escribir("rubrica_consenso.csv", ["case_id", "modelo", "texto", "tipo"]
             + [f"{c}_consenso" for c in CRITERIOS] + ["total_consenso"],
             [[j[k]["case_id"], j[k]["modelo"], j[k]["texto"], j[k]["tipo"], *cons[k], sum(cons[k])]
              for k in validos])

    # 3. Medias por modelo
    por_modelo = defaultdict(list)
    for k in validos:
        por_modelo[j[k]["modelo"]].append(k)
    filas = []
    for m, ks in sorted(por_modelo.items(), key=lambda x: -mean(sum(cons[k]) for k in x[1])):
        tj = mean(sum(j[k]["punt"]) for k in ks)
        tf = mean(sum(f[k]["punt"]) for k in ks)
        tc = mean(sum(cons[k]) for k in ks)
        filas.append([m, len(ks), round(tj, 2), round(tf, 2), round(tc, 2)])
        print(f"  {m:32s} n={len(ks):3d} Jhon={tj:.2f} Fabian={tf:.2f} consenso={tc:.2f}")
    print(f"  {'Total':32s} n={len(validos):3d} consenso={mean(sum(cons[k]) for k in validos):.2f}")
    escribir("rubrica_modelos.csv", ["modelo", "n_validos", "total_jhon", "total_fabian", "total_consenso"], filas)

    # 4. Contraste de la puntuación de consenso con las métricas automáticas
    for metrica, i, nombre in [("cob_conceptos", 0, "conceptos"), ("cob_relaciones", 1, "relaciones"),
                               ("inventadas", 2, "fidelidad")]:
        ks = [k for k in validos if met.get(k, {}).get(metrica) is not None]
        rho = spearman([met[k][metrica] for k in ks], [cons[k][i] for k in ks])
        print(f"  Spearman {metrica} ~ {nombre} (consenso): rho={rho:.2f} (n={len(ks)})")

    # 5. Selección de la Fase 3: mayor total de consenso; desempate por fidelidad de consenso
    # y, si persiste, al azar con la semilla 2026.
    filas = []
    for t, tipo in FASE3.items():
        cand = sorted(k for k in validos if j[k]["texto"] == t and tipo in str(j[k]["tipo"]))
        azar = random.Random(SEMILLA)
        desempate = {k: azar.random() for k in cand}
        cand.sort(key=lambda k: (-sum(cons[k]), -cons[k][2], desempate[k]))
        for pos, k in enumerate(cand, 1):
            filas.append([t, tipo, pos, "sí" if pos <= 3 else "no", j[k]["modelo"], j[k]["case_id"],
                          sum(j[k]["punt"]), sum(f[k]["punt"]), sum(cons[k]), cons[k][2]])
    escribir("seleccion_fase3.csv", ["texto", "tipo", "orden", "seleccionado", "modelo", "case_id", "total_jhon",
                                     "total_fabian", "total_consenso", "fidelidad_consenso"], filas)
    for r in filas:
        print(f"  {r[0]:5s} {r[2]} {r[3]:2s} {r[4]:32s} J={r[6]:.0f} F={r[7]:.0f} consenso={r[8]:.1f} fid={r[9]}")

if __name__ == "__main__":
    main()
