"""Descarga artículos candidatos de Vikidia y propone qué párrafos usar como texto del corpus.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/buscar_candidatos.py corpus/candidatos_titulos.txt
    python3 scripts/buscar_candidatos.py corpus/candidatos_titulos_ampliacion.txt corpus/candidatos_ampliacion.json

Entrada: archivo de texto con una línea por candidato con el formato "Materia | Título".
Salida:
    fuentes/vikidia_<Título>.json     copia congelada de la respuesta de la API
    corpus/candidatos.json            (o el archivo indicado como segundo argumento) para cada candidato: revisión, palabras y párrafos propuestos

Regla automática de selección de párrafos (después se revisa a mano):
  - se recorren los párrafos en orden, saltando títulos de sección ('== ... ==');
  - se detiene al llegar a secciones finales (Referencias, Enlaces externos, Véase también, Notas...);
  - se acumulan párrafos hasta alcanzar al menos MIN_PALABRAS sin superar MAX_PALABRAS;
  - el candidato se descarta si no alcanza MIN_PALABRAS.
"""

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
API = "https://es.vikidia.org/w/api.php"
MIN_PALABRAS, MAX_PALABRAS = 120, 320
SECCIONES_FINALES = re.compile(r"^==+\s*(Referencias|Enlaces externos|Véase también|Notas|Bibliografía|Fuentes|Galería|Enlaces)\s*==+", re.I)


def descargar(titulo: str) -> dict:
    parametros = {"action": "query", "prop": "extracts|info", "inprop": "url", "explaintext": 1,
                  "redirects": 1, "format": "json", "titles": titulo}
    peticion = urllib.request.Request(API + "?" + urllib.parse.urlencode(parametros),
                                      headers={"User-Agent": "TFM-UNIR-corpus/1.0"})
    with urllib.request.urlopen(peticion, timeout=30) as r:
        return json.loads(r.read())


def proponer(extracto: str) -> tuple[list[int], int]:
    lista = [l for l in extracto.split("\n") if l.strip()]
    elegidos, palabras = [], 0
    for i, p in enumerate(lista):
        if SECCIONES_FINALES.match(p.strip()):
            break
        if p.strip().startswith("=="):
            continue
        n = len(p.split())
        if palabras + n > MAX_PALABRAS:
            if palabras >= MIN_PALABRAS:
                break
            continue
        elegidos.append(i)
        palabras += n
        if palabras >= MIN_PALABRAS and palabras >= 0.8 * MAX_PALABRAS:
            break
    return elegidos, palabras


def main() -> int:
    entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "corpus/candidatos_titulos.txt"
    salida = Path(sys.argv[2]) if len(sys.argv) > 2 else BASE / "corpus/candidatos.json"
    candidatos = []
    for linea in entrada.read_text(encoding="utf-8").splitlines():
        if not linea.strip() or linea.startswith("#"):
            continue
        materia, titulo = [x.strip() for x in linea.split("|", 1)]
        ruta = BASE / "fuentes" / f"vikidia_{titulo.replace(' ', '_')}.json"
        if not ruta.exists():
            datos = descargar(titulo)
            ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
            time.sleep(0.3)
        pagina = next(iter(json.loads(ruta.read_text(encoding="utf-8"))["query"]["pages"].values()))
        if "missing" in pagina:
            candidatos.append({"titulo": titulo, "materia": materia, "estado": "no existe"})
            ruta.unlink()
            continue
        parrafos, palabras = proponer(pagina["extract"])
        candidatos.append({
            "titulo": pagina["title"], "materia": materia, "revision": pagina["lastrevid"],
            "archivo_fuente": str(ruta.relative_to(BASE)), "palabras_propuestas": palabras,
            "parrafos_propuestos": parrafos,
            "estado": "apto" if palabras >= MIN_PALABRAS else "demasiado corto",
        })
    salida.write_text(json.dumps(candidatos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    aptos = [c for c in candidatos if c["estado"] == "apto"]
    print(f"{len(candidatos)} candidatos · {len(aptos)} aptos")
    for c in candidatos:
        print(f"  {c['estado']:<16} {c['materia']:<22} {c['titulo']:<40} {c.get('palabras_propuestas', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
