"""Pruebas de los scripts de la Persona 2.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/pruebas.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acuerdo_krippendorff import alpha_nominal  # noqa: E402
from metricas_fidelidad import calcular, leer_mermaid  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
corpus = {t["id"]: t for t in json.loads((BASE / "corpus/corpus_eso_v1.json").read_text(encoding="utf-8"))["textos"]}
fallos = 0


def comprobar(nombre, obtenido, esperado):
    global fallos
    ok = obtenido == esperado
    fallos += not ok
    print(f"{'OK   ' if ok else 'FALLO'} {nombre}: {obtenido!r}" + ("" if ok else f" (esperado {esperado!r})"))


# --- lectura de Mermaid
_, nodos, aristas = leer_mermaid("flowchart LR\n  A[Uno] --> B[Dos] --> C[Tres]\n  A -- texto --> C\n  B & C --> D[Cuatro]")
comprobar("cadena y '&': nº de nodos", len(nodos), 4)
comprobar("cadena y '&': nº de conexiones", len(aristas), 5)
comprobar("etiqueta '-- texto -->'", next(e for o, d, e in aristas if (o, d) == ("A", "C")), "texto")

_, nodos, aristas = leer_mermaid("graph TD\n  X((Sol)) -.-> Y{¿Lluvia?}\n  %% comentario\n  Y ==>|sí| Z[(Océano)]")
comprobar("formas de nodo", sorted(nodos.values()), ["Océano", "Sol", "¿Lluvia?"])
comprobar("flechas punteadas y gruesas", len(aristas), 2)

# --- métricas sobre los ejemplos sintéticos
r = calcular(corpus["T01"], (BASE / "ejemplos/T01_flujo_ejemplo.mmd").read_text(encoding="utf-8"))
comprobar("T01 cobertura de conceptos", r["cobertura_conceptos"], round(9 / 13, 4))
comprobar("T01 cobertura de relaciones", r["cobertura_relaciones"], round(8 / 16, 4))
comprobar("T01 tasa de inventadas", r["tasa_relaciones_inventadas"], round(2 / 10, 4))
comprobar("T01 conceptos omitidos", r["conceptos_omitidos"], ["C02", "C11", "C12", "C13"])

r = calcular(corpus["T04"], (BASE / "ejemplos/T04_mindmap_ejemplo.mmd").read_text(encoding="utf-8"))
comprobar("T04 (mindmap) relaciones correctas", r["cobertura_relaciones"], round(9 / 18, 4))
comprobar("T04 (mindmap) tasa de inventadas", r["tasa_relaciones_inventadas"], 0.0)

r = calcular(corpus["T07"], (BASE / "ejemplos/T07_secuencia_ejemplo.mmd").read_text(encoding="utf-8"))
comprobar("T07 (secuencia) cobertura de conceptos", r["cobertura_conceptos"], round(6 / 14, 4))
comprobar("T07 (secuencia) tasa de inventadas", r["tasa_relaciones_inventadas"], round(1 / 4, 4))

# --- niveles de corrección de las relaciones (texto sintético)
SINT = {"id": "TX", "conceptos": [
    {"id": "C01", "etiqueta": "fotosíntesis", "sinonimos": []},
    {"id": "C02", "etiqueta": "oxígeno", "sinonimos": []},
    {"id": "C03", "etiqueta": "dióxido de carbono", "sinonimos": []},
    {"id": "C04", "etiqueta": "hoja", "sinonimos": []},
    {"id": "C05", "etiqueta": "planta", "sinonimos": []}],
    "relaciones": [
    {"id": "R01", "origen": "C01", "tipo": "produce", "destino": "C02", "etiqueta": "produce"},
    {"id": "R02", "origen": "C01", "tipo": "utiliza", "destino": "C03", "etiqueta": "utiliza"},
    {"id": "R03", "origen": "C04", "tipo": "parte_de", "destino": "C05", "etiqueta": "parte de"}]}
r = calcular(SINT, "flowchart TD\n A[Oxígeno] -->|produce| B[Fotosíntesis]\n C[Dióxido de carbono] --> B\n D[Planta] -->|tiene| E[Hoja]")
comprobar("nivel 1: los tres pares están unidos", r["cobertura_relaciones_par"], 1.0)
comprobar("nivel 2: la flecha causal invertida no cuenta", r["cobertura_relaciones"], round(2 / 3, 4))
comprobar("nivel 2: la invertida es inventada", r["tasa_relaciones_inventadas"], round(1 / 3, 4))
comprobar("nivel 3: 'tiene' equivale a 'parte de' invertido", r["acierto_tipo"], 1.0)
r = calcular(SINT, "flowchart TD\n B[Fotosíntesis] -->|forma parte de| A[Oxígeno]")
comprobar("nivel 3: tipo equivocado con par y sentido correctos", (r["cobertura_relaciones"], r["acierto_tipo"]), (round(1 / 3, 4), 0.0))
r = calcular(SINT, "sequenceDiagram\n participant P as Planta\n participant H as Hoja\n P->>H: realiza la fotosíntesis")
comprobar("secuencia: el texto del mensaje cuenta como concepto", r["cobertura_conceptos"], round(3 / 5, 4))

# --- alfa de Krippendorff (valores de referencia calculados a mano)
comprobar("alfa: acuerdo perfecto", alpha_nominal([[1, 1, 1], [0, 0, 0], [1, 1, 1]]), 1.0)
# 2 codificadores, 4 unidades, 1 desacuerdo: tres '1' y cinco '0' (n=8), D_o=2/8=0.25,
# D_e=(3*5+5*3)/(8*7)=30/56=0.5357 -> alfa = 1 - 0.25/0.5357 = 0.5333
comprobar("alfa: un desacuerdo", round(alpha_nominal([[1, 1], [0, 0], [1, 0], [0, 0]]), 4), 0.5333)
comprobar("alfa: unidad con un solo valor se ignora", round(alpha_nominal([[1, 1], [0, 0], [1, 0], [0, 0], [1, None]]), 4), 0.5333)

print(f"\n{'Todas las pruebas superadas' if not fallos else f'{fallos} pruebas fallidas'}")
sys.exit(1 if fallos else 0)
