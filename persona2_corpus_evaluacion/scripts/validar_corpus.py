"""Valida el corpus: estructura (JSON Schema) y coherencia de la anotación.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/validar_corpus.py [corpus/corpus_eso_v1.json]

Comprobaciones:
  1. El JSON cumple corpus/corpus.schema.json.
  2. Los identificadores de textos, conceptos y relaciones no se repiten.
  3. Cada relación y cada paso de la secuencia apuntan a conceptos existentes.
  4. Cada 'evidencia' aparece literalmente en el texto (ignorando mayúsculas y espacios repetidos).
  5. Cada concepto aparece en el texto (por su etiqueta o por alguno de sus sinónimos).
  6. Ningún concepto queda aislado (sin ninguna relación) y no hay dos relaciones entre el mismo par.
  7. num_palabras coincide con el texto y el texto tiene una longitud razonable (80-400 palabras).
Devuelve código 0 si no hay errores (los avisos no bloquean).
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

BASE = Path(__file__).resolve().parent.parent


def normalizar(cadena: str) -> str:
    cadena = unicodedata.normalize("NFC", cadena).lower()
    return re.sub(r"\s+", " ", cadena).strip()


def main() -> int:
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "corpus/corpus_eso_v1.json"
    corpus = json.loads(ruta.read_text(encoding="utf-8"))
    esquema = json.loads((BASE / "corpus/corpus.schema.json").read_text(encoding="utf-8"))

    errores, avisos = [], []

    validador = Draft202012Validator(esquema, format_checker=FormatChecker())
    for e in sorted(validador.iter_errors(corpus), key=lambda e: list(e.path)):
        ubicacion = "/".join(str(p) for p in e.path) or "(raíz)"
        errores.append(f"Esquema [{ubicacion}]: {e.message}")

    ids_texto = set()
    for t in corpus.get("textos", []):
        tid = t.get("id", "?")
        if tid in ids_texto:
            errores.append(f"{tid}: id de texto repetido")
        ids_texto.add(tid)
        texto_n = normalizar(t.get("texto", ""))

        ids_c = [c["id"] for c in t.get("conceptos", [])]
        ids_r = [r["id"] for r in t.get("relaciones", [])]
        for nombre, ids in (("concepto", ids_c), ("relación", ids_r)):
            repetidos = {i for i in ids if ids.count(i) > 1}
            if repetidos:
                errores.append(f"{tid}: id de {nombre} repetido: {sorted(repetidos)}")
        conceptos = set(ids_c)

        for c in t.get("conceptos", []):
            if normalizar(c["evidencia"]) not in texto_n:
                errores.append(f"{tid}/{c['id']}: la evidencia no aparece en el texto: «{c['evidencia']}»")
            formas = [c["etiqueta"], *c.get("sinonimos", [])]
            if not any(normalizar(f) in texto_n for f in formas):
                avisos.append(f"{tid}/{c['id']}: ni la etiqueta «{c['etiqueta']}» ni sus sinónimos aparecen literalmente en el texto")

        usados = set()
        for r in t.get("relaciones", []):
            for extremo in ("origen", "destino"):
                if r[extremo] not in conceptos:
                    errores.append(f"{tid}/{r['id']}: {extremo} {r[extremo]} no existe")
            if r["origen"] == r["destino"]:
                errores.append(f"{tid}/{r['id']}: origen y destino son el mismo concepto")
            if normalizar(r["evidencia"]) not in texto_n:
                errores.append(f"{tid}/{r['id']}: la evidencia no aparece en el texto: «{r['evidencia']}»")
            usados.update((r["origen"], r["destino"]))

        pares = {}
        for r in t.get("relaciones", []):
            pares.setdefault(tuple(sorted((r["origen"], r["destino"]))), []).append(r["id"])
        for par, ids in pares.items():
            if len(ids) > 1:
                avisos.append(f"{tid}: las relaciones {ids} unen los mismos conceptos {par[0]}-{par[1]} (redundantes para las métricas)")

        aislados = conceptos - usados
        if aislados:
            avisos.append(f"{tid}: conceptos sin ninguna relación: {sorted(aislados)}")

        secuencia = t.get("secuencia")
        if secuencia:
            for paso in secuencia["pasos"]:
                if paso not in conceptos:
                    errores.append(f"{tid}: el paso de secuencia {paso} no existe")

        palabras = len(t.get("texto", "").split())
        if t.get("num_palabras") != palabras:
            errores.append(f"{tid}: num_palabras={t.get('num_palabras')} pero el texto tiene {palabras}")
        if not 80 <= palabras <= 400:
            avisos.append(f"{tid}: el texto tiene {palabras} palabras (rango recomendado: 80-400)")

    print(f"Corpus: {ruta.name} · {len(corpus.get('textos', []))} textos")
    for t in corpus.get("textos", []):
        print(f"  {t['id']}  {t['titulo']:<22} {t['tipo_texto']:<14} {t['num_palabras']:>4} palabras  "
              f"{len(t['conceptos']):>2} conceptos  {len(t['relaciones']):>2} relaciones")
    for a in avisos:
        print("AVISO:", a)
    for e in errores:
        print("ERROR:", e)
    print(f"\nResultado: {len(errores)} errores, {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
