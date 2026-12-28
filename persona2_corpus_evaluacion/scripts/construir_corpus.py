"""Construye el corpus JSON a partir de las fuentes descargadas, la selección y las anotaciones.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/construir_corpus.py              # usa las fuentes guardadas en fuentes/
    python3 scripts/construir_corpus.py --descargar  # vuelve a descargar los artículos de Vikidia

Entradas:
    corpus/seleccion_textos.json  -> qué artículo, revisión y párrafos forman cada texto
    corpus/anotaciones.json       -> conceptos y relaciones de referencia de cada texto
    fuentes/*.json                -> respuesta original de la API de Vikidia (copia congelada)

Salida:
    corpus/corpus_eso_v1.json
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
API = "https://es.vikidia.org/w/api.php"
TIPOS_DIAGRAMA = ["flujo", "secuencia", "mapa_conceptual", "esquema_jerarquico"]


def descargar(articulo: str, destino: Path) -> None:
    """Descarga el texto plano de un artículo de Vikidia y guarda la respuesta completa."""
    parametros = {
        "action": "query", "prop": "extracts|info", "inprop": "url",
        "explaintext": 1, "redirects": 1, "format": "json", "titles": articulo,
    }
    url = API + "?" + urllib.parse.urlencode(parametros)
    peticion = urllib.request.Request(url, headers={"User-Agent": "TFM-UNIR-corpus/1.0"})
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        destino.write_bytes(respuesta.read())


def leer_pagina(ruta: Path) -> dict:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return next(iter(datos["query"]["pages"].values()))


def parrafos(extracto: str) -> list[str]:
    """Divide el texto plano en párrafos no vacíos (misma regla que la usada al seleccionar)."""
    return [linea for linea in extracto.split("\n") if linea.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--descargar", action="store_true", help="descargar de nuevo los artículos")
    args = parser.parse_args()

    seleccion = json.loads((BASE / "corpus/seleccion_textos.json").read_text(encoding="utf-8"))
    anotaciones = json.loads((BASE / "corpus/anotaciones.json").read_text(encoding="utf-8"))
    fuente_general = seleccion["fuente"]
    # Los 24 textos del experimento: referencia revisada por consenso de los dos autores.
    ruta_24 = BASE.parent / "persona1_diagramas/experimento_24/seleccion_24_textos.json"
    REVISADOS_CONSENSO = set(json.loads(ruta_24.read_text(encoding="utf-8"))["ids"]) if ruta_24.exists() else set()

    textos, sin_anotar = [], []
    for item in seleccion["textos"]:
        ruta_fuente = BASE / item["archivo_fuente"]
        if args.descargar or not ruta_fuente.exists():
            print(f"Descargando {item['articulo']}...")
            descargar(item["articulo"], ruta_fuente)
        pagina = leer_pagina(ruta_fuente)

        if pagina.get("lastrevid") != item["revision"]:
            print(f"AVISO {item['id']}: la revisión descargada ({pagina.get('lastrevid')}) "
                  f"no coincide con la seleccionada ({item['revision']}). Revisa los párrafos.",
                  file=sys.stderr)

        lista = parrafos(pagina["extract"])
        seleccionados = [lista[i].strip() for i in item["parrafos"]]
        for i, p in zip(item["parrafos"], seleccionados):
            if p.startswith("=="):
                raise ValueError(f"{item['id']}: el párrafo {i} es un título de sección")
        texto = "\n\n".join(seleccionados)

        anot = anotaciones["anotaciones"].get(item["id"])
        if anot is None:
            sin_anotar.append(item["id"])
            continue
        textos.append({
            "id": item["id"],
            "titulo": pagina["title"],
            "materia": item["materia"],
            "curso_propuesto": item["curso_propuesto"],
            "tipo_texto": item["tipo_texto"],
            "url_fuente": f"https://es.vikidia.org/w/index.php?oldid={item['revision']}",
            "fuente": {
                "articulo": pagina["title"],
                "url": pagina["fullurl"],
                "url_revision": f"https://es.vikidia.org/w/index.php?oldid={item['revision']}",
                "revision": item["revision"],
                "parrafos_seleccionados": item["parrafos"],
                "fecha_consulta": item.get("fecha_consulta", fuente_general["fecha_consulta"]),
                "licencia": fuente_general["licencia"],
                "modificaciones": "Ninguna. Texto literal de los párrafos seleccionados, unidos con una línea en blanco; se eliminan solo los espacios iniciales y finales de cada párrafo.",
            },
            "texto": texto,
            "num_palabras": len(texto.split()),
            "conceptos": anot["conceptos"],
            "relaciones": anot["relaciones"],
            "secuencia": anot.get("secuencia"),
            "diagramas_esperados": list(dict.fromkeys(["mapa_conceptual", item["diagrama_recomendado"]])),
            "diagrama_recomendado": item["diagrama_recomendado"],
            "conjunto": item["conjunto"],
            "revision_referencia": item["revision_referencia"],
            "notas": anot.get("notas", ""),
            "validacion": ({
                "estado": "revisado_consenso_autores",
                "anotador": anotaciones["anotador"],
                "validadores": ["Jhon Rangel", "Fabian Gonzalez"],
                "alpha_krippendorff": None,
                "observaciones": ("Referencia revisada de forma conjunta por los dos autores y ajustada por "
                                  "consenso (sin doble revisión independiente, por falta de tiempo; no hay α "
                                  "entre autores). Correcciones en corpus/correcciones_referencia_24.md. "
                                  "Pendiente del contraste docente en 4 textos (Fase 3)."),
            } if item["id"] in REVISADOS_CONSENSO else {
                "estado": "pendiente",
                "anotador": anotaciones["anotador"],
                "validadores": [],
                "alpha_krippendorff": None,
                "observaciones": "Referencia propuesta por la Persona 2; pendiente de validación por docentes (Fase 1).",
            }),
        })

    corpus = {
        "metadatos": {
            "nombre": "Corpus de textos curriculares de ESO para generación de diagramas",
            "version": "2.0",
            "fecha_creacion": anotaciones["fecha"],
            "descripcion": "Textos de ESO en español con conceptos y relaciones de referencia para evaluar la fidelidad semántica de diagramas generados por modelos de lenguaje.",
            "fuente": {
                "repositorio": fuente_general["repositorio"],
                "licencia": fuente_general["licencia"],
                "url_licencia": fuente_general["url_licencia"],
            },
            "tipos_relacion": anotaciones["tipos_relacion"],
            "tipos_diagrama": TIPOS_DIAGRAMA,
        },
        "textos": textos,
    }

    salida = BASE / "corpus/corpus_eso_v1.json"
    salida.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Corpus generado: {salida.relative_to(BASE)} ({len(textos)} textos)")
    if sin_anotar:
        print(f"AVISO: {len(sin_anotar)} textos seleccionados aún sin anotar (no se incluyen): {', '.join(sin_anotar)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
