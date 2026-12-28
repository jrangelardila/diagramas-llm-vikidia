"""Construye el diccionario que traduce las etiquetas de las flechas a tipos de relación.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/construir_diccionario_tipos.py

Entrada: corpus/corpus_eso_v1.json (etiquetas y tipos de las relaciones de referencia).
Salida:  corpus/diccionario_tipos.json

Procedimiento: cada etiqueta se normaliza y se divide en palabras; se descartan las palabras
vacías y cada palabra se reduce a su raíz (sus cinco primeras letras). Para cada raíz se cuenta
en qué tipos de relación aparece. Se conservan las raíces que aparecen al menos tres veces y
cuyo tipo más frecuente reúne al menos el 60 % de los casos, salvo que ese tipo sea
se_relaciona_con, que no aporta información sobre el tipo. El script informa además de la
exactitud del diccionario sobre la propia referencia (validación dejando fuera cada texto).
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metricas_fidelidad import normalizar  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
VACIAS = set("el la los las lo un una unos unas de del al a en y o u e que se su sus por con para "
             "es son ser como mas muy entre sobre sin desde hasta le les".split())
MIN_APARICIONES, MIN_PROPORCION = 3, 0.6


def raices(etiqueta: str) -> list[str]:
    return [p[:5] for p in normalizar(etiqueta).split() if p not in VACIAS and len(p) >= 3]


def construir(relaciones: list[dict]) -> dict:
    cuentas = defaultdict(Counter)
    for r in relaciones:
        for raiz in set(raices(r["etiqueta"])):
            cuentas[raiz][r["tipo"]] += 1
    diccionario = {}
    for raiz, c in cuentas.items():
        tipo, n = c.most_common(1)[0]
        total = sum(c.values())
        if total >= MIN_APARICIONES and n / total >= MIN_PROPORCION and tipo != "se_relaciona_con":
            diccionario[raiz] = {"tipo": tipo, "apariciones": total, "proporcion": round(n / total, 3)}
    return diccionario


def clasificar(etiqueta: str, diccionario: dict) -> str | None:
    votos = Counter()
    for raiz in raices(etiqueta):
        if raiz in diccionario:
            votos[diccionario[raiz]["tipo"]] += diccionario[raiz]["proporcion"]
    if not votos:
        return None
    (t1, v1), *resto = votos.most_common(2)
    return None if resto and resto[0][1] == v1 else t1


def main() -> int:
    from metricas_fidelidad import mismo_grupo  # noqa: E402
    textos = json.loads((BASE / "corpus/corpus_eso_v1.json").read_text(encoding="utf-8"))["textos"]
    todas = [r for t in textos for r in t["relaciones"]]
    diccionario = construir(todas)
    # validación dejando fuera cada texto
    aciertos = evaluables = clasificadas = 0
    for t in textos:
        d = construir([r for x in textos if x["id"] != t["id"] for r in x["relaciones"]])
        for r in t["relaciones"]:
            if r["tipo"] == "se_relaciona_con":
                continue
            evaluables += 1
            tipo = clasificar(r["etiqueta"], d)
            if tipo:
                clasificadas += 1
                aciertos += mismo_grupo(tipo, r["tipo"])
    salida = {
        "descripcion": __doc__.split("\n\n")[0] + " Generado por scripts/construir_diccionario_tipos.py.",
        "validacion_dejando_fuera_cada_texto": {
            "relaciones_con_tipo": evaluables,
            "etiquetas_clasificadas": clasificadas,
            "cobertura": round(clasificadas / evaluables, 3),
            "exactitud_de_las_clasificadas": round(aciertos / clasificadas, 3),
        },
        "raices": dict(sorted(diccionario.items())),
    }
    (BASE / "corpus/diccionario_tipos.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    v = salida["validacion_dejando_fuera_cada_texto"]
    print(f"{len(diccionario)} raíces · clasifica el {v['cobertura']:.0%} de las etiquetas con tipo · "
          f"exactitud {v['exactitud_de_las_clasificadas']:.0%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
