"""Prepara la hoja de la rúbrica interna de los autores para los diagramas válidos de una corrida.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/preparar_hoja_rubrica.py "../persona1_diagramas/experimento_24/resultados/run_final_20261203_085952" \
        --evaluador "Persona 2" [--paquete "evaluacion_rubrica_24/hoja_ciega"] [--semilla 2026]

Qué hace:
  1. Toma los diagramas válidos al final del proceso (los únicos que tienen imagen).
  2. Los ordena al azar con la semilla fija: primero las combinaciones texto-tipo y, dentro de
     cada una, los modelos. Así cada evaluador valora seguidos los diagramas de un mismo texto
     y no puede deducir el modelo por la posición. Con la misma semilla, los dos autores
     reciben los mismos códigos (D001, D002...) en el mismo orden.
  3. Copia cada imagen y su código Mermaid original con el nombre del código, sin el modelo
     (evaluación ciega), en <paquete>/imagenes y <paquete>/codigo.
  4. Escribe la clave código → modelo en resultados/experimento_24/clave_rubrica_autores.csv,
     fuera del paquete que se entrega a los evaluadores.
  5. Crea <paquete>/Evaluacion_rubrica_<evaluador>.xlsx con las hojas Instrucciones,
     Evaluación, Textos, Rúbrica y Progreso.

Requiere openpyxl.
"""

import argparse
import csv
import json
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path, PureWindowsPath

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

BASE = Path(__file__).resolve().parent.parent
NOMBRES_TIPO = {"mapa_conceptual": "Mapa conceptual", "esquema_jerarquico": "Esquema jerárquico",
                "flujo": "Diagrama de flujo", "secuencia": "Diagrama de secuencia"}
AZUL, GRIS, VERDE = "0096CC", "F2F2F2", "E2EFDA"
CRITERIOS = [
    ("Conceptos clave",
     "Faltan la mayoría de los conceptos de la referencia o predominan conceptos irrelevantes.",
     "Aparecen algunos conceptos de la referencia, pero faltan otros importantes.",
     "Aparecen los conceptos centrales de la referencia (hoja Textos), aunque con otras palabras."),
    ("Relaciones",
     "Las conexiones son mayoritariamente incorrectas, con el sentido invertido o sin significado.",
     "Algunas conexiones son correctas, pero hay omisiones importantes, sentidos invertidos o etiquetas que no corresponden.",
     "Las conexiones unen los conceptos que el texto relaciona, con el sentido y la palabra de enlace adecuados."),
    ("Fidelidad a la fuente",
     "Contiene afirmaciones que contradicen el texto o varias afirmaciones inventadas.",
     "No contradice el texto, pero añade alguna afirmación que el texto no hace.",
     "Todo lo que afirma el diagrama está respaldado por el texto."),
    ("Legibilidad",
     "No se puede leer: texto cortado o superpuesto, cruces que impiden seguir las flechas o tamaño ilegible.",
     "Se lee con esfuerzo: muchos cruces, nodos muy cargados o una estructura que no corresponde al tipo de diagrama.",
     "Se lee con facilidad y la estructura corresponde al tipo de diagrama."),
]


def ruta_en_corrida(corrida: Path, ruta: str) -> Path:
    partes = PureWindowsPath(ruta).parts
    return corrida / partes[-2] / partes[-1]


def borde() -> Border:
    lado = Side(style="thin", color="BFBFBF")
    return Border(left=lado, right=lado, top=lado, bottom=lado)


def cabecera(hoja, fila: int, valores: list[str], anchos: list[float]) -> None:
    for col, (valor, ancho) in enumerate(zip(valores, anchos), 1):
        celda = hoja.cell(row=fila, column=col, value=valor)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        celda.border = borde()
        hoja.column_dimensions[get_column_letter(col)].width = ancho


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("corrida")
    parser.add_argument("--evaluador", required=True, help='por ejemplo, "Persona 2"')
    parser.add_argument("--paquete", default=str(BASE / "evaluacion_rubrica_24/hoja_ciega"))
    parser.add_argument("--clave", default=str(BASE / "resultados/experimento_24/clave_rubrica_autores.csv"))
    parser.add_argument("--corpus", default=str(BASE / "corpus/corpus_eso_v1.json"))
    parser.add_argument("--semilla", type=int, default=2026)
    args = parser.parse_args()

    corrida, paquete = Path(args.corrida), Path(args.paquete)
    textos = {t["id"]: t for t in json.loads(Path(args.corpus).read_text(encoding="utf-8"))["textos"]}
    filas = [f for f in csv.DictReader(open(corrida / "resultados.csv", encoding="utf-8-sig"))
             if f["final_render_ok"].strip().lower() == "true"]

    # ---------------------------------------------------------------- orden y códigos
    grupos = defaultdict(list)
    for f in filas:
        grupos[(f["text_id"], f["diagram_type"])].append(f)
    rng = random.Random(args.semilla)
    claves = sorted(grupos)
    rng.shuffle(claves)
    orden = []
    for clave in claves:
        miembros = sorted(grupos[clave], key=lambda f: f["model"])
        rng.shuffle(miembros)
        orden += miembros

    (paquete / "imagenes").mkdir(parents=True, exist_ok=True)
    (paquete / "codigo").mkdir(parents=True, exist_ok=True)
    Path(args.clave).parent.mkdir(parents=True, exist_ok=True)
    registros = []
    for n, f in enumerate(orden, 1):
        codigo = f"D{n:03d}"
        reparado = f["initial_render_ok"].strip().lower() != "true"
        shutil.copyfile(ruta_en_corrida(corrida, f["render_png"]), paquete / "imagenes" / f"{codigo}.png")
        shutil.copyfile(ruta_en_corrida(corrida, f["mermaid_original"]), paquete / "codigo" / f"{codigo}_original.mmd")
        if reparado:
            shutil.copyfile(ruta_en_corrida(corrida, f["mermaid_final"]), paquete / "codigo" / f"{codigo}_reparado.mmd")
        registros.append({"codigo": codigo, "case_id": f["case_id"], "modelo": f["model"], "texto_id": f["text_id"],
                          "tipo_diagrama": f["diagram_type"], "reparado": "Sí" if reparado else "No",
                          "grupo": claves.index((f["text_id"], f["diagram_type"])) + 1})
    with open(args.clave, "w", newline="", encoding="utf-8") as fh:
        escritor = csv.DictWriter(fh, fieldnames=list(registros[0]))
        escritor.writeheader()
        escritor.writerows(registros)

    # ---------------------------------------------------------------- libro
    libro = Workbook()
    ajuste = Alignment(wrap_text=True, vertical="top")

    # Instrucciones
    hoja = libro.active
    hoja.title = "Instrucciones"
    hoja.column_dimensions["A"].width = 120
    lineas = [
        (f"Rúbrica interna de los autores · Evaluador: {args.evaluador}", Font(bold=True, size=14, color=AZUL)),
        (f"Corrida {corrida.name}: {len(filas)} diagramas válidos de 24 textos del conjunto de evaluación "
         f"(6 modelos, 1 repetición). Los 61 diagramas no válidos no se valoran: no tienen imagen y sus "
         f"coberturas son nulas en la evaluación automática.", None),
        ("", None),
        ("Evaluación ciega", Font(bold=True)),
        ("Cada diagrama se identifica solo con un código (D001...). El modelo que lo generó no aparece en este "
         "libro ni en los nombres de los archivos. La clave está guardada aparte y no debe consultarse hasta que "
         "los dos autores hayan terminado.", None),
        ("", None),
        ("Cómo valorar", Font(bold=True)),
        ("1. Trabaja en la hoja Evaluación, en orden. Los diagramas de un mismo texto y tipo van seguidos "
         "(columna Grupo), así que basta con leer el texto una vez por grupo.", None),
        ("2. Abre el texto con el enlace «Ver texto»: la hoja Textos muestra el texto completo y la referencia de "
         "conceptos y relaciones con la que se valoran los conceptos clave.", None),
        ("3. Abre la imagen con el enlace de la columna Imagen y mírala al 100 %, sin ampliar. Todas se "
         "exportaron con la misma configuración de mermaid-cli (ancho máximo de 800 píxeles).", None),
        ("4. Puntúa los cuatro criterios de 0 a 2 según la hoja Rúbrica. El total y el estado se calculan solos.", None),
        ("5. Si das 0 o 1 en algún criterio, escribe en Notas el motivo concreto (por ejemplo, «invierte "
         "corazón → sangre», «falta el concepto ventrículo»).", None),
        ("6. Diagramas reparados (columna Reparado = Sí): la salida original del modelo no era válida y la imagen "
         "procede de su reparación. Valora conceptos, relaciones y fidelidad sobre el código original (enlace "
         "Código original) y la legibilidad sobre la imagen.", None),
        ("7. Valora cada diagrama de forma independiente, sin comparar con el otro autor. Los desacuerdos de más "
         "de un punto se discuten al final hasta llegar a un consenso.", None),
        ("", None),
        ("Para qué sirve", Font(bold=True)),
        ("Medir el acuerdo entre los dos autores (α de Krippendorff ordinal), contrastar las métricas automáticas "
         "con un juicio humano y seleccionar los 12 diagramas de la Fase 3 (los tres mejores de cada uno de los "
         "cuatro textos elegidos para el alumnado).", None),
        ("", None),
        ("Los enlaces funcionan si este libro se mantiene en la misma carpeta que las subcarpetas imagenes y codigo.",
         Font(italic=True)),
    ]
    for i, (texto, fuente) in enumerate(lineas, 1):
        celda = hoja.cell(row=i, column=1, value=texto)
        celda.alignment = Alignment(wrap_text=True, vertical="top")
        if fuente:
            celda.font = fuente

    # Textos
    textos_hoja = libro.create_sheet("Textos")
    cabecera(textos_hoja, 1, ["ID", "Título", "Materia", "Curso", "Tipos de diagrama", "Texto",
                              "Conceptos clave de referencia", "Relaciones de referencia"],
             [7, 18, 16, 9, 18, 70, 34, 55])
    fila_de_texto = {}
    ids = sorted({f["text_id"] for f in filas}, key=lambda x: int(x[1:]))
    for i, tid in enumerate(ids, 2):
        t = textos[tid]
        etiqueta = {c["id"]: c["etiqueta"] for c in t["conceptos"]}
        conceptos = "\n".join(f"• {c['etiqueta']}" + (f" ({', '.join(c['sinonimos'])})" if c.get("sinonimos") else "")
                              for c in t["conceptos"])
        relaciones = "\n".join(f"• {etiqueta[r['origen']]} —{r['etiqueta']}→ {etiqueta[r['destino']]}"
                               for r in t["relaciones"])
        valores = [tid, t["titulo"], t["materia"], t["curso_propuesto"],
                   ", ".join(NOMBRES_TIPO[x] for x in t["diagramas_esperados"]), t["texto"], conceptos, relaciones]
        for col, valor in enumerate(valores, 1):
            celda = textos_hoja.cell(row=i, column=col, value=valor)
            celda.alignment = ajuste
            celda.border = borde()
        textos_hoja.row_dimensions[i].height = max(150, 15 * max(len(t["relaciones"]), len(t["conceptos"])))
        fila_de_texto[tid] = i
    textos_hoja.freeze_panes = "C2"

    # Evaluación
    ev = libro.create_sheet("Evaluación", 1)
    columnas = ["Nº", "Grupo", "Código", "Texto", "Título", "Tipo de diagrama", "Ver texto", "Imagen",
                "Código original", "Reparado", "Conceptos clave (0-2)", "Relaciones (0-2)",
                "Fidelidad a la fuente (0-2)", "Legibilidad (0-2)", "Total /8", "Notas", "Estado", "Evaluador"]
    cabecera(ev, 1, columnas, [5, 7, 8, 7, 18, 18, 10, 10, 12, 9, 12, 11, 12, 11, 8, 45, 11, 11])
    ev.row_dimensions[1].height = 45
    validacion = DataValidation(type="whole", operator="between", formula1="0", formula2="2", allow_blank=True,
                                showErrorMessage=True, errorTitle="Valor no válido",
                                error="Escribe 0, 1 o 2 según la hoja Rúbrica.")
    ev.add_data_validation(validacion)
    for i, r in enumerate(registros, 2):
        t = textos[r["texto_id"]]
        valores = [i - 1, r["grupo"], r["codigo"], r["texto_id"], t["titulo"], NOMBRES_TIPO[r["tipo_diagrama"]],
                   "Ver texto", "Imagen", "Código original", r["reparado"], None, None, None, None,
                   f'=IF(COUNT(K{i}:N{i})=4,SUM(K{i}:N{i}),"")', None,
                   f'=IF(COUNT(K{i}:N{i})=4,"Completo",IF(COUNT(K{i}:N{i})=0,"Pendiente","Incompleto"))',
                   args.evaluador]
        for col, valor in enumerate(valores, 1):
            celda = ev.cell(row=i, column=col, value=valor)
            celda.border = borde()
            celda.alignment = Alignment(vertical="center", wrap_text=(col == 16))
        ev.cell(row=i, column=7).hyperlink = f"#Textos!A{fila_de_texto[r['texto_id']]}"
        ev.cell(row=i, column=8).hyperlink = f"imagenes/{r['codigo']}.png"
        ev.cell(row=i, column=9).hyperlink = f"codigo/{r['codigo']}_original.mmd"
        for col in (7, 8, 9):
            ev.cell(row=i, column=col).font = Font(color="0563C1", underline="single")
        for col in range(11, 15):
            ev.cell(row=i, column=col).alignment = Alignment(horizontal="center", vertical="center")
            ev.cell(row=i, column=col).fill = PatternFill("solid", fgColor="FFF2CC")
        if r["grupo"] % 2 == 0:
            for col in list(range(1, 11)) + [15, 17, 18]:
                ev.cell(row=i, column=col).fill = PatternFill("solid", fgColor=GRIS)
    ultima = len(registros) + 1
    validacion.add(f"K2:N{ultima}")
    ev.conditional_formatting.add(f"Q2:Q{ultima}", FormulaRule(formula=[f'Q2="Completo"'],
                                                               fill=PatternFill("solid", fgColor=VERDE)))
    ev.freeze_panes = "D2"
    ev.auto_filter.ref = f"A1:R{ultima}"

    # Rúbrica
    rub = libro.create_sheet("Rúbrica")
    cabecera(rub, 1, ["Criterio", "0 · Deficiente", "1 · Parcial", "2 · Adecuado"], [20, 45, 45, 45])
    for i, criterio in enumerate(CRITERIOS, 2):
        for col, valor in enumerate(criterio, 1):
            celda = rub.cell(row=i, column=col, value=valor)
            celda.alignment = ajuste
            celda.border = borde()
            if col == 1:
                celda.font = Font(bold=True)
        rub.row_dimensions[i].height = 75
    rub.cell(row=7, column=1, value="Se puntúa siempre la salida original del modelo, con el texto fuente a la "
                                    "vista. La legibilidad se juzga sobre la imagen al 100 %.").font = Font(italic=True)

    # Progreso
    prog = libro.create_sheet("Progreso")
    cabecera(prog, 1, ["Tipo de diagrama", "Diagramas", "Completos", "Pendientes"], [24, 12, 12, 12])
    for i, (clave, nombre) in enumerate(NOMBRES_TIPO.items(), 2):
        prog.cell(row=i, column=1, value=nombre)
        prog.cell(row=i, column=2, value=f'=COUNTIF(\'Evaluación\'!F2:F{ultima},A{i})')
        prog.cell(row=i, column=3, value=f'=COUNTIFS(\'Evaluación\'!F2:F{ultima},A{i},\'Evaluación\'!Q2:Q{ultima},"Completo")')
        prog.cell(row=i, column=4, value=f"=B{i}-C{i}")
    prog.cell(row=6, column=1, value="Total").font = Font(bold=True)
    for col in "BCD":
        prog[f"{col}6"] = f"=SUM({col}2:{col}5)"
        prog[f"{col}6"].font = Font(bold=True)

    nombre = "Evaluacion_rubrica_" + "".join(ch for ch in args.evaluador if ch.isalnum()) + ".xlsx"
    libro.save(paquete / nombre)
    print(f"{len(registros)} diagramas → {paquete / nombre}")
    print(f"Clave (no compartir con los evaluadores) → {args.clave}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
