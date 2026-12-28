"""Calcula las métricas de fidelidad semántica de todos los diagramas generados por los modelos.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/evaluar_lote.py <carpeta_generaciones> [--salida resultados/metricas_semanticas.csv]

Estructura esperada de la carpeta (acordada con la Persona 1):
    <carpeta_generaciones>/<modelo>/<texto_id>_<tipo_diagrama>[_<repeticion>].mmd
    p. ej.: generaciones/qwen3-4b/T01_flujo_1.mmd
            generaciones/llama3.1-8b/T120_secuencia_3.mmd
            generaciones/phi4-mini/T04_esquema_jerarquico_2.mmd
Tipos de diagrama válidos: flujo, secuencia, mapa_conceptual, esquema_jerarquico.

Los archivos que no siguen el patrón se ignoran y se informa de ellos.
El CSV de salida tiene una fila por diagrama y se puede unir con los resultados técnicos
de la Persona 1 (validez, reparaciones, tiempos) mediante las columnas modelo, texto_id,
tipo_diagrama y repeticion. La columna conjunto (desarrollo o evaluacion) permite excluir
de los análisis comparativos los textos usados para ajustar las instrucciones.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metricas_fidelidad import calcular  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
PATRON = re.compile(r"^(T\d{2,3})_(flujo|secuencia|mapa_conceptual|esquema_jerarquico)(?:_(\d+))?\.mmd$")
COLUMNAS = ["modelo", "texto_id", "conjunto", "tipo_diagrama", "repeticion", "archivo", "tipo_mermaid", "num_nodos",
            "num_conexiones", "cobertura_conceptos", "cobertura_relaciones", "tasa_relaciones_inventadas",
            "cobertura_relaciones_par", "tasa_relaciones_inventadas_par", "acierto_tipo", "conexiones_tipo_evaluables",
            "conceptos_omitidos", "nodos_sin_emparejar"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("carpeta")
    parser.add_argument("--salida", default=str(BASE / "resultados/metricas_semanticas.csv"))
    parser.add_argument("--corpus", default=str(BASE / "corpus/corpus_eso_v1.json"))
    args = parser.parse_args()

    textos = {t["id"]: t for t in json.loads(Path(args.corpus).read_text(encoding="utf-8"))["textos"]}
    filas, ignorados = [], []
    for archivo in sorted(Path(args.carpeta).glob("*/*.mmd")):
        m = PATRON.match(archivo.name)
        if not m or m.group(1) not in textos:
            ignorados.append(str(archivo))
            continue
        r = calcular(textos[m.group(1)], archivo.read_text(encoding="utf-8"))
        filas.append({
            "modelo": archivo.parent.name, "texto_id": m.group(1),
            "conjunto": textos[m.group(1)]["conjunto"], "tipo_diagrama": m.group(2),
            "repeticion": m.group(3) or "1", "archivo": str(archivo),
            **{k: r[k] for k in ("tipo_mermaid", "num_nodos", "num_conexiones", "cobertura_conceptos",
                                 "cobertura_relaciones", "tasa_relaciones_inventadas",
                                 "cobertura_relaciones_par", "tasa_relaciones_inventadas_par",
                                 "acierto_tipo", "conexiones_tipo_evaluables")},
            "conceptos_omitidos": " ".join(r["conceptos_omitidos"]),
            "nodos_sin_emparejar": " | ".join(r["nodos_sin_emparejar"]),
        })

    with open(args.salida, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(filas)
    print(f"{len(filas)} diagramas evaluados → {args.salida}")
    for i in ignorados:
        print(f"Ignorado (no sigue el patrón): {i}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
