"""Genera el contenido del formulario de validación docente a partir del corpus.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/exportar_para_formulario.py
    python3 scripts/exportar_para_formulario.py --manifiesto "../persona1_diagramas/experimento_24/seleccion_24_textos.json"

Sin argumentos: instrumentos/contenido_formulario_validacion.md, con cada texto que revisan los
docentes según el plan inicial (campo revision_referencia = docentes_comun o docente_individual).
Con --manifiesto: instrumentos/contenido_formulario_validacion_24.md, solo con los textos del
experimento (lista "ids" del manifiesto): los revisaron los dos autores de forma conjunta, por consenso, y los cuatro de la
Fase 3 se contrastan, además, con docentes en su formulario.
En ambos casos, sus conceptos y sus relaciones se escriben en lenguaje natural, listos para copiar
en las cuadrículas de Google Forms.
"""

import argparse
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--manifiesto", help="JSON con la lista 'ids' de los textos del experimento")
args = parser.parse_args()

corpus = json.loads((BASE / "corpus/corpus_eso_v1.json").read_text(encoding="utf-8"))
lineas = [
    "# Contenido de la revisión de la referencia",
    "",
    "Generado automáticamente con `scripts/exportar_para_formulario.py` a partir de "
    "`corpus/corpus_eso_v1.json`. No editar a mano: si cambia el corpus, se vuelve a generar.",
    "",
]
REVISION = {"docentes_comun": "subconjunto común (lo valoran los tres docentes de la materia)",
            "docente_individual": "validación individual (un docente de la materia)"}
if args.manifiesto:
    ids = json.loads(Path(args.manifiesto).read_text(encoding="utf-8"))["ids"]
    seleccion = sorted((x for x in corpus["textos"] if x["id"] in ids), key=lambda x: (x["materia"], int(x["id"][1:])))
    lineas.insert(4, f"Textos del experimento ({len(seleccion)}): revisados de forma conjunta por los dos autores, que ajustaron la referencia por consenso; los de la Fase 3 se contrastan además con docentes.")
    lineas.insert(5, "")
else:
    seleccion = [x for x in corpus["textos"] if x["revision_referencia"] in REVISION]
FASE3 = {"T12", "T101", "T131", "T107"}  # textos de la Fase 3 (memoria, tab:textos-fase3)
# Equivalencia por edad entre los cursos de ESO del corpus y los grados de Colombia,
# donde se realiza la Fase 3 (memoria, apartado «Fase 3: validación didáctica»).
GRADO_COLOMBIA = {"1.º ESO": "grado 7.º", "2.º ESO": "grado 8.º", "3.º ESO": "grado 9.º", "4.º ESO": "grado 10.º"}
for t in seleccion:
    etiquetas = {c["id"]: c["etiqueta"] for c in t["conceptos"]}
    lineas += [
        "---", "",
        f"## {t['id']} · {t['titulo']}",
        "",
        f"**Materia:** {t['materia']} · **Curso propuesto:** {t['curso_propuesto']}"
        f"{' (' + GRADO_COLOMBIA[t['curso_propuesto']] + ' en Colombia)' if t['curso_propuesto'] in GRADO_COLOMBIA else ''} · "
        f"**Tipo de texto:** {t['tipo_texto'].replace('_', ' ')} · **Palabras:** {t['num_palabras']}",
        "",
        f"**Revisión:** {('revisión conjunta de los autores, por consenso + contraste docente (Fase 3)' if t['id'] in FASE3 else 'revisión conjunta de los autores, por consenso') if args.manifiesto else REVISION[t['revision_referencia']]}",
        "",
        f"**Fuente:** [{t['fuente']['articulo']}]({t['fuente']['url_revision']}) (Vikidia, {t['fuente']['licencia']})",
        "",
        "### Texto", "",
        *[f"> {p}" if p else ">" for p in t["texto"].split("\n")],
        "",
        "### Conceptos clave (filas de la pregunta B)", "",
        *[f"- {c['id']} · {c['etiqueta']}" for c in t["conceptos"]],
        "",
        "### Relaciones esenciales (filas de la pregunta C)", "",
        *[f"- {r['id']} · {etiquetas[r['origen']]} → {r['etiqueta']} → {etiquetas[r['destino']]}" for r in t["relaciones"]],
        "",
    ]
    if t.get("notas"):
        lineas += [f"*Nota para el equipo (no incluir en el formulario):* {t['notas']}", ""]

salida = BASE / ("instrumentos/contenido_formulario_validacion_24.md" if args.manifiesto
                 else "instrumentos/contenido_formulario_validacion.md")
salida.write_text("\n".join(lineas), encoding="utf-8")
print(f"Generado: {salida.relative_to(BASE)}")
