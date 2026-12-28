"""Análisis de la corrida de generación de la Fase 2 (evaluación automática y estadística).

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/analizar_experimento.py "../persona1_diagramas/experimento_24/resultados/run_final_20261203_085952"
        [--salida resultados/experimento_24] [--semilla 2026] [--bootstrap 5000]

Entrada: la carpeta de una corrida del generador (resultados.csv, mermaid_original,
mermaid_reparado...) y el corpus.
Salida (en --salida):
    metricas_por_diagrama.csv  una fila por diagrama: validez, reparaciones, recursos y métricas
    resumen.json               agregados, intervalos de confianza y contrastes
    resumen.md                 las mismas cifras en tablas legibles

Reglas (apartado «Evaluación automática» y «Análisis de los datos» de la memoria):
  - Las métricas de contenido se calculan sobre el código final válido (original o reparado).
    Un diagrama no válido al final tiene coberturas nulas; la tasa de relaciones inventadas
    y el acierto del tipo solo se calculan sobre diagramas válidos.
  - Análisis inferencial principal: los 24 mapas conceptuales, un bloque independiente por
    texto. Validez final: Q de Cochran y McNemar exacta por pares. Coberturas: Friedman con
    W de Kendall y Wilcoxon por pares con correlación biserial de rangos. Corrección de Holm.
  - Los 40 bloques texto-tipo no son independientes (16 comparten texto con otro bloque).
    Para ellos se informa, de forma complementaria, la diferencia media entre cada par de
    modelos con un intervalo bootstrap que remuestrea textos (conglomerados).
  - Intervalos de confianza del 95 % por bootstrap remuestreando textos.
  - Precisión de conceptos: nodos del diagrama emparejados con la referencia / nodos;
    F1 de conceptos: media armónica de precisión y cobertura (diagramas válidos).

Requiere numpy y scipy.
"""

import argparse
import csv
import itertools
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path, PureWindowsPath

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metricas_fidelidad import calcular  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
TIPOS = ["mapa_conceptual", "esquema_jerarquico", "flujo", "secuencia"]
CURSOS_FASE3 = {"1.º ESO", "2.º ESO"}


def es_verdad(valor) -> bool:
    return str(valor).strip().lower() == "true"


def ruta_en_corrida(corrida: Path, ruta: str) -> Path | None:
    """Convierte una ruta absoluta de Windows del CSV en la ruta dentro de la carpeta de la corrida."""
    if not ruta:
        return None
    partes = PureWindowsPath(ruta).parts
    return corrida / partes[-2] / partes[-1]


def holm(pvalores: dict) -> dict:
    orden = sorted(pvalores, key=pvalores.get)
    m, acumulado, salida = len(orden), 0.0, {}
    for i, clave in enumerate(orden):
        acumulado = max(acumulado, min(1.0, (m - i) * pvalores[clave]))
        salida[clave] = acumulado
    return salida


def cochran_q(matriz: np.ndarray) -> tuple[float, float]:
    """matriz: bloques x tratamientos con 0/1."""
    k = matriz.shape[1]
    col, fila, total = matriz.sum(axis=0), matriz.sum(axis=1), matriz.sum()
    den = k * total - (fila ** 2).sum()
    if den == 0:
        return float("nan"), 1.0
    q = (k - 1) * (k * (col ** 2).sum() - total ** 2) / den
    return float(q), float(stats.chi2.sf(q, k - 1))


def mcnemar_exacta(a: np.ndarray, b: np.ndarray) -> tuple[float, int, int]:
    n10, n01 = int(((a == 1) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
    if n10 + n01 == 0:
        return 1.0, n10, n01
    return float(stats.binomtest(n10, n10 + n01, 0.5).pvalue), n10, n01


def biserial_rangos(x: np.ndarray, y: np.ndarray) -> float:
    d = x - y
    d = d[d != 0]
    if len(d) == 0:
        return 0.0
    rangos = stats.rankdata(np.abs(d))
    return float((rangos[d > 0].sum() - rangos[d < 0].sum()) / rangos.sum())


def friedman(matriz: np.ndarray) -> dict:
    n, k = matriz.shape
    if n < 2 or np.all(matriz == matriz[:, :1]):
        return {"n": n, "chi2": None, "p": None, "W": None}
    chi2, p = stats.friedmanchisquare(*matriz.T)
    return {"n": n, "chi2": round(float(chi2), 3), "p": float(p), "W": round(float(chi2) / (n * (k - 1)), 3)}


def por_pares(matriz: np.ndarray, modelos: list[str], binaria: bool) -> list[dict]:
    p, info = {}, {}
    for i, j in itertools.combinations(range(len(modelos)), 2):
        a, b = matriz[:, i], matriz[:, j]
        if binaria:
            pv, n10, n01 = mcnemar_exacta(a, b)
            info[(i, j)] = {"discordantes": [n10, n01]}
        else:
            pv = 1.0 if np.all(a == b) else float(stats.wilcoxon(a, b, zero_method="wilcox").pvalue)
            info[(i, j)] = {"r_biserial": round(biserial_rangos(a, b), 3)}
        p[(i, j)] = pv
    ajust = holm(p)
    return [{"a": modelos[i], "b": modelos[j], "p": p[(i, j)], "p_holm": ajust[(i, j)], **info[(i, j)]}
            for i, j in p]


def bootstrap_media(filas: list[dict], clave: str, textos: list[str], reps: int, semilla: int) -> list:
    por_texto = defaultdict(list)
    for f in filas:
        if f[clave] is not None:
            por_texto[f["texto_id"]].append(f[clave])
    disponibles = [t for t in textos if por_texto[t]]
    if not disponibles:
        return [None, None]
    rng = np.random.default_rng(semilla)
    medias = []
    for _ in range(reps):
        muestra = rng.choice(disponibles, size=len(disponibles), replace=True)
        valores = [v for t in muestra for v in por_texto[t]]
        medias.append(np.mean(valores))
    return [round(float(np.percentile(medias, 2.5)), 3), round(float(np.percentile(medias, 97.5)), 3)]


def media(valores) -> float | None:
    valores = [v for v in valores if v is not None]
    return round(float(np.mean(valores)), 3) if valores else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("corrida")
    parser.add_argument("--corpus", default=str(BASE / "corpus/corpus_eso_v1.json"))
    parser.add_argument("--salida", default=str(BASE / "resultados/experimento_24"))
    parser.add_argument("--semilla", type=int, default=2026)
    parser.add_argument("--bootstrap", type=int, default=5000)
    args = parser.parse_args()

    corrida, salida = Path(args.corrida), Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    textos = {t["id"]: t for t in json.loads(Path(args.corpus).read_text(encoding="utf-8"))["textos"]}
    filas_corrida = list(csv.DictReader(open(corrida / "resultados.csv", encoding="utf-8-sig")))
    modelos = list(dict.fromkeys(f["model"] for f in filas_corrida))

    # ------------------------------------------------------------ métricas por diagrama
    filas = []
    for f in filas_corrida:
        texto = textos[f["text_id"]]
        valido = es_verdad(f["final_render_ok"])
        fila = {
            "case_id": f["case_id"], "modelo": f["model"], "texto_id": f["text_id"],
            "materia": texto["materia"], "curso": texto["curso_propuesto"], "conjunto": texto["conjunto"],
            "revision_referencia": texto["revision_referencia"], "tipo_diagrama": f["diagram_type"],
            "valido_primer_intento": int(es_verdad(f["initial_render_ok"])), "valido_final": int(valido),
            "reparaciones": int(f["repair_attempts_used"] or 0), "estructura_json_ok": int(es_verdad(f["intermediate_json_ok"])),
            "segundos_caso": float(f["case_wall_seconds"] or 0), "segundos_api": float(f["api_seconds"] or 0),
            "tokens_salida": int(f["output_tokens"] or 0), "energia_gpu_wh": float(f["gpu_energy_estimated_wh"] or 0),
            "vram_modelo_mb": float(f["ollama_model_vram_mb"] or 0),
            "cobertura_conceptos": 0.0, "cobertura_relaciones": 0.0, "cobertura_relaciones_par": 0.0,
            "precision_conceptos": None, "f1_conceptos": None,
            "tasa_relaciones_inventadas": None, "tasa_relaciones_inventadas_par": None,
            "acierto_tipo": None, "conexiones_tipo_evaluables": 0, "tipos_correctos": 0, "num_conexiones": None,
            "relaciones_recuperadas": "",
        }
        if valido:
            codigo = ruta_en_corrida(corrida, f["mermaid_final"]).read_text(encoding="utf-8")
            r = calcular(texto, codigo)
            omitidas = set(r["relaciones_omitidas"])
            fila.update({k: r[k] for k in ("cobertura_conceptos", "cobertura_relaciones", "cobertura_relaciones_par",
                                           "tasa_relaciones_inventadas", "tasa_relaciones_inventadas_par",
                                           "acierto_tipo", "conexiones_tipo_evaluables", "num_conexiones")})
            fila["tipos_correctos"] = sum(1 for c in r["conexiones"] if c["tipo_correcto"])
            pr, co = r["precision_conceptos"], r["cobertura_conceptos"]
            fila["precision_conceptos"] = pr
            fila["f1_conceptos"] = round(2 * pr * co / (pr + co), 4) if pr + co else 0.0
            fila["relaciones_recuperadas"] = " ".join(x["id"] for x in texto["relaciones"] if x["id"] not in omitidas)
        filas.append(fila)

    with open(salida / "metricas_por_diagrama.csv", "w", newline="", encoding="utf-8") as fh:
        escritor = csv.DictWriter(fh, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)

    ids_textos = sorted({f["texto_id"] for f in filas})
    resumen = {"corrida": str(corrida.name), "diagramas": len(filas), "textos": len(ids_textos),
               "combinaciones": len({(f["texto_id"], f["tipo_diagrama"]) for f in filas}),
               "modelos": modelos, "semilla": args.semilla, "bootstrap": args.bootstrap}

    # ------------------------------------------------------------ descriptivos
    def descriptivos(grupo: list[dict], con_ic: bool) -> dict:
        validos = [f for f in grupo if f["valido_final"]]
        d = {
            "n": len(grupo), "validos_primer_intento": sum(f["valido_primer_intento"] for f in grupo),
            "validos_final": len(validos), "reparados_con_exito": sum(f["valido_final"] and not f["valido_primer_intento"] for f in grupo),
            "reparaciones_media": media(f["reparaciones"] for f in grupo),
            "estructura_json_ok": sum(f["estructura_json_ok"] for f in grupo),
            "cobertura_conceptos": media(f["cobertura_conceptos"] for f in grupo),
            "cobertura_relaciones": media(f["cobertura_relaciones"] for f in grupo),
            "cobertura_relaciones_par": media(f["cobertura_relaciones_par"] for f in grupo),
            "cobertura_conceptos_validos": media(f["cobertura_conceptos"] for f in validos),
            "cobertura_relaciones_validos": media(f["cobertura_relaciones"] for f in validos),
            "precision_conceptos_validos": media(f["precision_conceptos"] for f in validos),
            "f1_conceptos_validos": media(f["f1_conceptos"] for f in validos),
            "json_ok_y_valido": sum(f["estructura_json_ok"] and f["valido_final"] for f in grupo),
            "json_mal_y_valido": sum((not f["estructura_json_ok"]) and f["valido_final"] for f in grupo),
            "tasa_inventadas": media(f["tasa_relaciones_inventadas"] for f in validos),
            "tasa_inventadas_par": media(f["tasa_relaciones_inventadas_par"] for f in validos),
            "conexiones_media": media(f["num_conexiones"] for f in validos),
            "tipo_evaluables": sum(f["conexiones_tipo_evaluables"] for f in validos),
            "tipo_correctos": sum(f["tipos_correctos"] for f in validos),
            "segundos_caso": media(f["segundos_caso"] for f in grupo),
            "tokens_salida": media(f["tokens_salida"] for f in grupo),
            "energia_gpu_wh": round(sum(f["energia_gpu_wh"] for f in grupo), 2),
            "vram_modelo_mb": max(f["vram_modelo_mb"] for f in grupo),
        }
        d["acierto_tipo"] = round(d["tipo_correctos"] / d["tipo_evaluables"], 3) if d["tipo_evaluables"] else None
        if con_ic:
            for clave in ("cobertura_conceptos", "cobertura_relaciones"):
                d[clave + "_ic95"] = bootstrap_media(grupo, clave, ids_textos, args.bootstrap, args.semilla)
            d["tasa_inventadas_ic95"] = bootstrap_media(validos, "tasa_relaciones_inventadas", ids_textos,
                                                        args.bootstrap, args.semilla)
            d["validez_final_ic95"] = bootstrap_media(grupo, "valido_final", ids_textos, args.bootstrap, args.semilla)
        return d

    resumen["total"] = descriptivos(filas, True)
    resumen["por_modelo"] = {m: descriptivos([f for f in filas if f["modelo"] == m], True) for m in modelos}
    resumen["por_tipo"] = {t: descriptivos([f for f in filas if f["tipo_diagrama"] == t], False) for t in TIPOS}
    resumen["por_modelo_y_tipo"] = {m: {t: descriptivos([f for f in filas if f["modelo"] == m and f["tipo_diagrama"] == t], False)
                                        for t in TIPOS} for m in modelos}

    # ------------------------------------------------------------ contrastes
    def matriz(clave: str, tipos: list[str], solo_completos: bool = False) -> np.ndarray:
        bloques = sorted({(f["texto_id"], f["tipo_diagrama"]) for f in filas if f["tipo_diagrama"] in tipos})
        indice = {(f["texto_id"], f["tipo_diagrama"], f["modelo"]): f for f in filas}
        m = []
        for b in bloques:
            fila = [indice[(*b, mod)][clave] for mod in modelos]
            if any(v is None for v in fila):
                if solo_completos:
                    continue
                fila = [0.0 if v is None else v for v in fila]
            m.append(fila)
        return np.array(m, dtype=float)

    contrastes = {}
    for nombre, tipos in (("todos", TIPOS), ("mapa_conceptual", ["mapa_conceptual"])):
        mv = matriz("valido_final", tipos)
        q, p = cochran_q(mv)
        contrastes[f"validez_final_{nombre}"] = {"n": len(mv), "Q": round(q, 3), "p": p,
                                                 "pares": por_pares(mv, modelos, True)}
        for clave in ("cobertura_conceptos", "cobertura_relaciones"):
            mc = matriz(clave, tipos)
            contrastes[f"{clave}_{nombre}"] = {**friedman(mc), "pares": por_pares(mc, modelos, False)}
        mi = matriz("tasa_relaciones_inventadas", tipos, solo_completos=True)
        contrastes[f"tasa_inventadas_{nombre}"] = {**friedman(mi), "pares": por_pares(mi, modelos, False) if len(mi) > 1 else []}
    # Complemento con los 40 bloques: diferencia media entre modelos con bootstrap por texto
    def bootstrap_diferencias(clave: str) -> list[dict]:
        por_texto = defaultdict(lambda: defaultdict(list))
        for f in filas:
            por_texto[f["texto_id"]][f["modelo"]].append(float(f[clave] or 0))
        ids = sorted(por_texto)
        rng = np.random.default_rng(args.semilla)
        muestras = [rng.choice(ids, size=len(ids), replace=True) for _ in range(args.bootstrap)]
        res = []
        for a, b in itertools.combinations(modelos, 2):
            def dif(muestra):
                va = [v for t in muestra for v in por_texto[t][a]]
                vb = [v for t in muestra for v in por_texto[t][b]]
                return np.mean(va) - np.mean(vb)
            obs = dif(ids)
            boot = [dif(m) for m in muestras]
            lo, hi = np.percentile(boot, [2.5, 97.5])
            res.append({"a": a, "b": b, "diferencia": round(float(obs), 3),
                        "ic95": [round(float(lo), 3), round(float(hi), 3)], "excluye_0": bool(lo > 0 or hi < 0)})
        return res
    contrastes["bootstrap_conglomerados_40_bloques"] = {
        clave: bootstrap_diferencias(clave) for clave in ("valido_final", "cobertura_conceptos", "cobertura_relaciones")}
    resumen["contrastes"] = contrastes

    # ------------------------------------------------------------ relaciones por tipo
    recuperadas = defaultdict(lambda: [0, 0])
    for f in filas:
        if not f["valido_final"] or f["tipo_diagrama"] not in ("mapa_conceptual", "flujo"):
            continue
        ok = set(f["relaciones_recuperadas"].split())
        for r in textos[f["texto_id"]]["relaciones"]:
            recuperadas[r["tipo"]][0] += r["id"] in ok
            recuperadas[r["tipo"]][1] += 1
    resumen["recuperacion_por_tipo_relacion"] = {
        t: {"recuperadas": a, "total": b, "proporcion": round(a / b, 3)}
        for t, (a, b) in sorted(recuperadas.items(), key=lambda x: -x[1][1])}

    # ------------------------------------------------------------ errores finales
    errores = Counter()
    for f in filas_corrida:
        if es_verdad(f["final_render_ok"]):
            continue
        texto = ruta_en_corrida(corrida, f["error_log"]).read_text(encoding="utf-8", errors="replace")
        if "only one root" in texto:
            clase, categoria = "mindmap con más de una raíz", "estructural del tipo de diagrama"
        elif "Edge limit" in texto:
            clase, categoria = "límite de conexiones superado", "límite de la herramienta de renderizado"
        elif "UnknownDiagramError" in texto:
            clase, categoria = "reparación sin cabecera de diagrama", "sintaxis Mermaid"
        elif "Parse error" in texto or "Lexical error" in texto:
            clase, categoria = "error del analizador sintáctico", "sintaxis Mermaid"
        else:
            clase, categoria = "otro", "otro"
        errores[(categoria, clase, "sin reparación" if f["repair_attempts_used"] == "0" else "tras reparación")] += 1
    resumen["errores_finales"] = [{"categoria": g, "causa": c, "reparacion": r, "n": n}
                                  for (g, c, r), n in errores.most_common()]

    # ------------------------------------------------------------ textos de la Fase 3
    rng = random.Random(args.semilla)
    validos_por_par = Counter((f["texto_id"], f["tipo_diagrama"]) for f in filas if f["valido_final"])
    candidatos = {t: sorted(tx for (tx, ty), n in validos_por_par.items()
                            if ty == t and n >= 3 and textos[tx]["curso_propuesto"] in CURSOS_FASE3) for t in TIPOS}
    elegidos, materias = {}, set()
    for t in sorted(TIPOS, key=lambda x: len(candidatos[x])):   # primero los tipos con menos candidatos
        opciones = [x for x in candidatos[t] if textos[x]["materia"] not in materias] or candidatos[t]
        if opciones:
            elegidos[t] = rng.choice(opciones)
            materias.add(textos[elegidos[t]]["materia"])
    resumen["fase3"] = {"candidatos": candidatos,
                        "elegidos": {t: {"id": x, "titulo": textos[x]["titulo"], "materia": textos[x]["materia"],
                                         "curso": textos[x]["curso_propuesto"], "validos": validos_por_par[(x, t)]}
                                     for t, x in elegidos.items()}}

    (salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")

    # ------------------------------------------------------------ resumen legible
    lineas = [f"# Análisis de la corrida {corrida.name}", "",
              f"{len(filas)} diagramas · {len(ids_textos)} textos · {resumen['combinaciones']} combinaciones texto-tipo · {len(modelos)} modelos", "",
              "| Modelo | Válidos 1.º | Válidos final | Cob. conceptos [IC95] | Cob. relaciones [IC95] | Inventadas | Acierto tipo | s/caso |",
              "|---|---|---|---|---|---|---|---|"]
    for m, d in list(resumen["por_modelo"].items()) + [("Total", resumen["total"])]:
        lineas.append(f"| {m} | {d['validos_primer_intento']}/{d['n']} | {d['validos_final']}/{d['n']} | "
                      f"{d['cobertura_conceptos']} {d.get('cobertura_conceptos_ic95', '')} | "
                      f"{d['cobertura_relaciones']} {d.get('cobertura_relaciones_ic95', '')} | {d['tasa_inventadas']} | "
                      f"{d['acierto_tipo']} ({d['tipo_evaluables']}) | {d['segundos_caso']} |")
    lineas += ["", "## Contrastes", ""]
    for nombre, c in contrastes.items():
        if nombre == "bootstrap_conglomerados_40_bloques":
            for clave, pares in c.items():
                lineas.append(f"- **{clave}, 40 bloques, bootstrap por texto**: pares cuyo IC95 excluye 0:")
                lineas += [f"  - {x['a']} − {x['b']}: {x['diferencia']} {x['ic95']}" for x in pares if x["excluye_0"]]
            continue
        cab = f"Q={c['Q']}" if "Q" in c else f"chi2={c.get('chi2')}, W={c.get('W')}"
        lineas.append(f"- **{nombre}** (n={c['n']}): {cab}, p={c['p']}")
        for par in c["pares"]:
            if par["p_holm"] < 0.05:
                lineas.append(f"  - {par['a']} vs {par['b']}: p_holm={par['p_holm']:.4f} "
                              f"{par.get('r_biserial', par.get('discordantes'))}")
    (salida / "resumen.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"{len(filas)} diagramas analizados → {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
