"""Doble revisión independiente de la referencia de los 24 textos por los autores (Fase 1, OE1).

NOTA: no llegó a usarse. Por falta de tiempo, la referencia se revisó de forma conjunta y se ajustó
por consenso (ver la memoria); las hojas de revision_referencia/ quedaron sin cumplimentar.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/preparar_revision_referencia.py            # genera las dos hojas
    python3 scripts/preparar_revision_referencia.py --exportar # une las respuestas y calcula α

Generar: revision_referencia/Revision_referencia_24_Persona1.xlsx y ..._Persona2.xlsx,
idénticas, una para cada autor. Cada autor la cumplimenta por separado, sin ver la del otro:
  - Hoja «Textos»: texto completo, curso y tipos de diagrama propuestos, con su confirmación.
  - Hoja «Elementos»: una fila por concepto y por relación, con su cita literal, para
    clasificar como correcto / corregir / eliminar (y la corrección, si procede).
  - Hoja «Faltan»: conceptos o relaciones esenciales que falten, con la cita que los respalda.
No sobrescribe una hoja que ya exista (para no perder respuestas); usar --forzar para ello.

Exportar: lee las dos hojas, escribe resultados/revision_referencia_autores.csv en el formato
de plantilla_validacion_corpus.csv (validador A1 = Persona 1, A2 = Persona 2), calcula el α de
Krippendorff nominal con scripts/acuerdo_krippendorff.py y escribe
revision_referencia/desacuerdos.csv con los elementos que deben discutirse hasta el consenso.
"""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

BASE = Path(__file__).resolve().parent.parent
SALIDA = BASE / "revision_referencia"
MANIFIESTO = BASE.parent / "persona1_diagramas/experimento_24/seleccion_24_textos.json"
AUTORES = {"A1": "Persona1", "A2": "Persona2"}
DECISIONES = ["correcto", "corregir", "eliminar"]

CAB = PatternFill("solid", fgColor="0098CD")
BLANCO = Font(bold=True, color="FFFFFF")
AMARILLO = PatternFill("solid", fgColor="FFF2CC")
AJUSTE = Alignment(wrap_text=True, vertical="top")

INSTRUCCIONES = [
    "Revisión independiente de la referencia (Fase 1, OE1)",
    "",
    "Cumplimenta esta hoja SIN consultar la del otro autor. El acuerdo entre ambos se mide con el α de Krippendorff.",
    "La referencia mide la FIDELIDAD AL TEXTO: un elemento es correcto si el texto lo afirma, aunque fuera discutible fuera de él.",
    "",
    "Hoja «Textos»: confirma el curso y los tipos de diagrama propuestos (Sí/No) y, si no, indica la alternativa.",
    "Hoja «Elementos»: para cada concepto y relación, elige en la columna «Decisión»:",
    "   correcto: es esencial para entender el texto y está bien expresado.",
    "   corregir: es esencial, pero la etiqueta, el sentido o el tipo de la relación deben cambiar (escribe la corrección).",
    "   eliminar: no es esencial, o el texto no lo respalda.",
    "   En las relaciones, comprueba también el SENTIDO de la flecha y el TIPO.",
    "Hoja «Faltan»: añade los conceptos o relaciones esenciales que falten, con la cita literal que los respalda.",
    "",
    "Las celdas en amarillo están pendientes. Tiempo estimado: 6-8 minutos por texto (unas 3 horas en total).",
    "Regla de consenso: en los desacuerdos, solo se conserva o añade un elemento si el texto lo afirma de forma explícita.",
]


def cabecera(ws, columnas, anchos):
    ws.append(columnas)
    for i, ancho in enumerate(anchos, 1):
        celda = ws.cell(row=1, column=i)
        celda.fill, celda.font, celda.alignment = CAB, BLANCO, AJUSTE
        ws.column_dimensions[celda.column_letter].width = ancho
    ws.freeze_panes = "A2"


def generar(forzar):
    corpus = json.loads((BASE / "corpus/corpus_eso_v1.json").read_text(encoding="utf-8"))
    ids = json.loads(MANIFIESTO.read_text(encoding="utf-8"))["ids"]
    textos = sorted((t for t in corpus["textos"] if t["id"] in ids),
                    key=lambda t: (t["materia"], int(t["id"][1:])))
    assert len(textos) == 24, len(textos)
    assert all(t["conjunto"] == "evaluacion" for t in textos)
    SALIDA.mkdir(exist_ok=True)
    for codigo, nombre in AUTORES.items():
        ruta = SALIDA / f"Revision_referencia_24_{nombre}.xlsx"
        if ruta.exists() and not forzar:
            print(f"Ya existe, no se sobrescribe: {ruta.relative_to(BASE)}")
            continue
        wb = Workbook()
        ws = wb.active
        ws.title = "Instrucciones"
        for linea in INSTRUCCIONES:
            ws.append([linea])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([])
        ws.append([f"Revisor: {codigo} ({nombre})"])
        ws.column_dimensions["A"].width = 130

        wt = wb.create_sheet("Textos")
        cabecera(wt, ["Texto", "Título", "Materia", "Texto completo", "Curso propuesto",
                      "¿Curso correcto? (Sí/No)", "Curso alternativo", "Tipos de diagrama propuestos",
                      "¿Tipos correctos? (Sí/No)", "Tipos alternativos", "Comentario"],
                 [7, 22, 18, 90, 10, 12, 12, 26, 12, 20, 30])
        si_no = DataValidation(type="list", formula1='"Sí,No"', allow_blank=True)
        wt.add_data_validation(si_no)
        for t in textos:
            wt.append([t["id"], t["titulo"], t["materia"], t["texto"], t["curso_propuesto"], "", "",
                       ", ".join(t["diagramas_esperados"]), "", "", ""])
            fila = wt.max_row
            for col in (6, 9):
                si_no.add(wt.cell(row=fila, column=col))
            for c in wt[fila]:
                c.alignment = AJUSTE
            wt.row_dimensions[fila].height = 220
        for rango in (f"F2:F{wt.max_row}", f"I2:I{wt.max_row}"):
            wt.conditional_formatting.add(rango, FormulaRule(formula=[f"ISBLANK({rango.split(':')[0]})"], fill=AMARILLO))

        we = wb.create_sheet("Elementos")
        cabecera(we, ["Texto", "Título", "Elemento", "Tipo", "Origen", "Relación (etiqueta · tipo)",
                      "Destino / Concepto", "Sinónimos", "Cita literal", "Decisión", "Corrección", "Comentario"],
                 [7, 20, 8, 9, 22, 26, 24, 22, 55, 11, 30, 30])
        decision = DataValidation(type="list", formula1='"' + ",".join(DECISIONES) + '"', allow_blank=True)
        we.add_data_validation(decision)
        for t in textos:
            etq = {c["id"]: c["etiqueta"] for c in t["conceptos"]}
            for c in t["conceptos"]:
                we.append([t["id"], t["titulo"], c["id"], "concepto", "", "", c["etiqueta"],
                           ", ".join(c.get("sinonimos", [])), c["evidencia"], "", "", ""])
            for r in t["relaciones"]:
                we.append([t["id"], t["titulo"], r["id"], "relacion", etq[r["origen"]],
                           f"{r['etiqueta']} · {r['tipo']}", etq[r["destino"]], "", r["evidencia"], "", "", ""])
        for fila in we.iter_rows(min_row=2):
            for c in fila:
                c.alignment = AJUSTE
            decision.add(fila[9])
        we.conditional_formatting.add(f"J2:J{we.max_row}", FormulaRule(formula=["ISBLANK($J2)"], fill=AMARILLO))
        we.auto_filter.ref = f"A1:L{we.max_row}"

        wf = wb.create_sheet("Faltan")
        cabecera(wf, ["Texto", "Tipo (concepto/relacion)", "Propuesta (concepto, o origen → relación → destino)",
                      "Cita literal que lo respalda", "Comentario"], [7, 14, 50, 60, 30])
        tipo = DataValidation(type="list", formula1='"concepto,relacion"', allow_blank=True)
        wf.add_data_validation(tipo)
        tipo.add("B2:B300")
        wb.save(ruta)
        print(f"Generado: {ruta.relative_to(BASE)} ({len(textos)} textos, {we.max_row - 1} elementos)")


def exportar():
    filas, por_elemento = [], {}
    for codigo, nombre in AUTORES.items():
        ruta = SALIDA / f"Revision_referencia_24_{nombre}.xlsx"
        ws = load_workbook(ruta, read_only=True)["Elementos"]
        pendientes = 0
        for f in ws.iter_rows(min_row=2, values_only=True):
            if not f[0]:
                continue
            valor = (f[9] or "").strip().lower()
            pendientes += not valor
            filas.append({"validador": codigo, "texto_id": f[0], "elemento_id": f[2], "tipo_elemento": f[3],
                          "valoracion": valor, "comentario": f[10] or f[11] or ""})
            por_elemento.setdefault((f[0], f[2]), {"tipo": f[3], "cita": f[8]})[codigo] = (valor, f[10] or "")
        print(f"{codigo} ({nombre}): {pendientes} elementos sin decisión")
    csv_out = BASE / "resultados/revision_referencia_autores.csv"
    with csv_out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["validador", "texto_id", "elemento_id", "tipo_elemento", "valoracion", "comentario"])
        w.writeheader()
        w.writerows(x for x in filas if x["valoracion"])
    with (SALIDA / "desacuerdos.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["texto_id", "elemento_id", "tipo", "cita", "A1", "correccion_A1", "A2", "correccion_A2", "consenso"])
        n = 0
        for (tid, eid), d in por_elemento.items():
            a1, a2 = d.get("A1", ("", "")), d.get("A2", ("", ""))
            if a1[0] != a2[0] or "corregir" in (a1[0], a2[0]):
                w.writerow([tid, eid, d["tipo"], d["cita"], a1[0], a1[1], a2[0], a2[1], ""])
                n += 1
    print(f"Escrito: {csv_out.relative_to(BASE)}; {n} elementos para discutir en revision_referencia/desacuerdos.csv")
    subprocess.run([sys.executable, str(BASE / "scripts/acuerdo_krippendorff.py"), str(csv_out)], check=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exportar", action="store_true")
    ap.add_argument("--forzar", action="store_true", help="sobrescribe las hojas existentes")
    a = ap.parse_args()
    exportar() if a.exportar else generar(a.forzar)
