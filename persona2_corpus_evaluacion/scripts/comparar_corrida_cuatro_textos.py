"""Compara, en los mismos 36 casos, la corrida original con la corrida focalizada de cuatro textos.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/comparar_corrida_cuatro_textos.py

Entradas:
    ../persona1_diagramas/experimento_24/resultados/run_final_20261203_085952   corrida original (240 casos)
    ../persona1_diagramas/ejecucion final/run_cuatro_20261221T190345Z          corrida focalizada (36 casos)
    corpus/corpus_eso_v1.json                                                   referencia revisada
Salida (resultados/corrida_cuatro_textos/):
    comparacion_por_caso.csv   una fila por caso y corrida
    resumen.md                 totales y medias por corrida y por modelo

La corrida focalizada usa otro generador, otras instrucciones y otros parámetros (más tokens de
salida, hasta 6 reparaciones, reintentos del JSON y parada si el JSON no es válido). Por eso no se
mezcla con la corrida original: la comparación es solo descriptiva y no separa el efecto de cada
cambio. Las métricas de contenido se calculan sobre el código Mermaid final generado por el modelo;
los tres diagramas de respaldo construidos después a partir del JSON no son salidas del modelo y
cuentan como no válidos.
"""

import csv
import json
import sys
from pathlib import Path, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metricas_fidelidad import calcular  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
P1 = BASE.parent / "persona1_diagramas"
CORRIDAS = {
    "original": P1 / "experimento_24/resultados/run_final_20261203_085952",
    "focalizada": P1 / "ejecucion final/run_cuatro_20261221T190345Z",
}
SALIDA = BASE / "resultados/corrida_cuatro_textos"


def es_verdad(valor) -> bool:
    return str(valor).strip().lower() == "true"


def ruta_en_corrida(corrida: Path, ruta: str) -> Path:
    partes = PureWindowsPath(ruta).parts
    return corrida / partes[-2] / partes[-1]


def media(valores):
    valores = [v for v in valores if v is not None]
    return round(sum(valores) / len(valores), 3) if valores else None


def main() -> int:
    textos = {t["id"]: t for t in json.loads((BASE / "corpus/corpus_eso_v1.json").read_text(encoding="utf-8"))["textos"]}
    filas_por_corrida = {n: {f["case_id"]: f for f in csv.DictReader(open(c / "resultados.csv", encoding="utf-8-sig"))}
                         for n, c in CORRIDAS.items()}
    casos = list(filas_por_corrida["focalizada"])
    filas = []
    for nombre, corrida in CORRIDAS.items():
        for caso in casos:
            f = filas_por_corrida[nombre][caso]
            valido = es_verdad(f["final_render_ok"])
            fila = {"corrida": nombre, "case_id": caso, "modelo": f["model"], "texto_id": f["text_id"],
                    "tipo_diagrama": f["diagram_type"], "json_ok": int(es_verdad(f["intermediate_json_ok"])),
                    "valido_primer_intento": int(es_verdad(f["initial_render_ok"])), "valido_final": int(valido),
                    "reparaciones": int(f["repair_attempts_used"] or 0),
                    "segundos_caso": float(f["case_wall_seconds"] or 0), "tokens_salida": int(f["output_tokens"] or 0),
                    "cobertura_conceptos": 0.0, "cobertura_relaciones": 0.0, "precision_conceptos": None,
                    "tasa_relaciones_no_respaldadas": None}
            if valido:
                r = calcular(textos[f["text_id"]], ruta_en_corrida(corrida, f["mermaid_final"]).read_text(encoding="utf-8"))
                fila.update(cobertura_conceptos=r["cobertura_conceptos"], cobertura_relaciones=r["cobertura_relaciones"],
                            precision_conceptos=r["precision_conceptos"],
                            tasa_relaciones_no_respaldadas=r["tasa_relaciones_inventadas"])
            filas.append(fila)

    SALIDA.mkdir(parents=True, exist_ok=True)
    with open(SALIDA / "comparacion_por_caso.csv", "w", newline="", encoding="utf-8") as fh:
        escritor = csv.DictWriter(fh, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)

    def resumen(grupo):
        validos = [f for f in grupo if f["valido_final"]]
        return {"n": len(grupo), "json_ok": sum(f["json_ok"] for f in grupo),
                "valido_1": sum(f["valido_primer_intento"] for f in grupo),
                "valido_final": sum(f["valido_final"] for f in grupo),
                "cob_conceptos": media([f["cobertura_conceptos"] for f in grupo]),
                "cob_relaciones": media([f["cobertura_relaciones"] for f in grupo]),
                "cob_conceptos_validos": media([f["cobertura_conceptos"] for f in validos]),
                "cob_relaciones_validos": media([f["cobertura_relaciones"] for f in validos]),
                "precision": media([f["precision_conceptos"] for f in validos]),
                "no_respaldadas": media([f["tasa_relaciones_no_respaldadas"] for f in validos]),
                "segundos": media([f["segundos_caso"] for f in grupo]),
                "tokens": media([f["tokens_salida"] for f in grupo])}

    claves = ["n", "json_ok", "valido_1", "valido_final", "cob_conceptos", "cob_relaciones", "cob_conceptos_validos",
              "cob_relaciones_validos", "precision", "no_respaldadas", "segundos", "tokens"]
    lineas = ["# Corrida original frente a corrida focalizada (mismos 36 casos)", "",
              "Comparación descriptiva; las dos corridas difieren en generador, instrucciones y parámetros.", "",
              "| Corrida | " + " | ".join(claves) + " |", "|" + "---|" * (len(claves) + 1)]
    for nombre in CORRIDAS:
        r = resumen([f for f in filas if f["corrida"] == nombre])
        lineas.append(f"| {nombre} | " + " | ".join(str(r[k]) for k in claves) + " |")
    lineas += ["", "## Por modelo", "", "| Modelo | Corrida | " + " | ".join(claves) + " |", "|" + "---|" * (len(claves) + 2)]
    for modelo in dict.fromkeys(f["modelo"] for f in filas):
        for nombre in CORRIDAS:
            r = resumen([f for f in filas if f["corrida"] == nombre and f["modelo"] == modelo])
            lineas.append(f"| {modelo} | {nombre} | " + " | ".join(str(r[k]) for k in claves) + " |")
    (SALIDA / "resumen.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
