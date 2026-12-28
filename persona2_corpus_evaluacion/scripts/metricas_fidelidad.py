"""Métricas de fidelidad semántica de un diagrama Mermaid frente a la referencia del corpus.

Uso (desde la carpeta persona2_corpus_evaluacion):
    python3 scripts/metricas_fidelidad.py --texto T01 --diagrama ejemplos/T01_flujo_ejemplo.mmd
    python3 scripts/metricas_fidelidad.py --texto T01 --diagrama archivo.mmd --json   # salida en JSON

Métricas (apartado «Evaluación automática» de la memoria):
    cobertura_conceptos   = |C_gen ∩ C_ref| / |C_ref|
    cobertura_relaciones  = |R_gen ∩ R_ref| / |R_ref|
    tasa_inventadas       = |R_gen \\ R_ref| / |R_gen|

Procedimiento:
  1. Se extraen del código Mermaid los nodos (texto visible) y las conexiones entre ellos.
     Tipos admitidos: flowchart/graph, mindmap (jerarquía por sangría) y sequenceDiagram
     (participantes y mensajes; el texto de cada mensaje se empareja también con los conceptos).
  2. Cada nodo se empareja con un concepto de referencia si su texto coincide con la etiqueta
     o con un sinónimo: igualdad, inclusión de la forma en el nodo (o del nodo en la forma, solo si
     el nodo tiene al menos dos palabras y no es la forma de otro concepto) o similitud >= 0,85
     (difflib), tras normalizar (minúsculas, sin tildes ni signos).
  3. Corrección de cada conexión, en tres niveles:
     - Nivel 1 (par): une dos conceptos relacionados en la referencia, sin mirar el sentido.
       Métricas *_par (análisis complementario).
     - Nivel 2 (par y sentido): además, si la relación de referencia es de un tipo con sentido
       (causa, produce, precede, transforma_en), la flecha va en el mismo sentido: de la causa
       al efecto, del proceso a su producto o de lo anterior a lo posterior. En los demás tipos
       se aceptan ambos sentidos, porque la dirección es una convención de dibujo: en los de
       estructura (es_un, parte_de, tiene, tiene_fase, ejemplo_de, ubicado_en) se puede dibujar del
       todo a la parte o al revés; en utiliza y realiza, un diagrama de flujo dibuja la entrada
       entrando en el proceso («dióxido de carbono → fase oscura» por «la fase oscura utiliza
       dióxido de carbono»); y se_relaciona_con y no_tiene no tienen un sentido fijo. En los
       esquemas jerárquicos (mindmap) tampoco se exige el sentido.
       Métricas principales: cobertura_relaciones y tasa_relaciones_inventadas.
     - Nivel 3 (tipo): en las conexiones correctas en el nivel 2 que tienen etiqueta y cuya
       relación de referencia tiene tipo (no se_relaciona_con), la etiqueta se traduce a un tipo
       con corpus/diccionario_tipos.json y se compara con el de la referencia, aceptando los tipos
       equivalentes. Métrica secundaria: acierto_tipo (sobre las conexiones evaluables).
  4. Una conexión es inventada si no es correcta en el nivel considerado (incluidas las que
     unen nodos que no se han podido emparejar con ningún concepto).
"""

import argparse
import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
UMBRAL_SIMILITUD = 0.85

# ---------------------------------------------------------------- normalización


def normalizar(cadena: str) -> str:
    cadena = unicodedata.normalize("NFD", cadena.lower())
    cadena = "".join(ch for ch in cadena if unicodedata.category(ch) != "Mn")
    cadena = re.sub(r"<br\s*/?>", " ", cadena)
    cadena = re.sub(r"[^a-z0-9ñ ]", " ", cadena)
    return re.sub(r"\s+", " ", cadena).strip()


# ---------------------------------------------------------------- lectura de Mermaid

FORMA_NODO = r"(\[\[.*?\]\]|\[\(.*?\)\]|\(\[.*?\]\)|\(\(\(.*?\)\)\)|\(\(.*?\)\)|\{\{.*?\}\}|\[/.*?/\]|\[\\.*?\\\]|\[.*?\]|\(.*?\)|\{.*?\}|>.*?\])"
RE_NODO = re.compile(r"^\s*([A-Za-z0-9_À-ſ]+)\s*" + FORMA_NODO + r"?\s*(?::::\S+)?\s*$")
RE_FLECHA = re.compile(r"\s*(?:<)?(?:-{2,}|={2,}|-\.+-|~{3,})(?:>|o|x)?(?:\|([^|]*)\|)?\s*")
RE_FLECHA_TEXTO = re.compile(r"(--|==|-\.)\s*([^->=|][^>]*?)\s*(-->|==>|\.->|---)")


def texto_de_forma(forma: str) -> str:
    texto = forma.strip()
    while len(texto) >= 2 and texto[0] in "[({>/\\" and texto[-1] in "])}/\\":
        texto = texto[1:-1].strip()
    return texto.strip('"').strip()


def leer_flowchart(lineas: list[str]) -> tuple[dict, list]:
    nodos, aristas = {}, []

    def registrar(token: str) -> str | None:
        token = token.strip().rstrip(";")
        if not token:
            return None
        m = RE_NODO.match(token)
        if not m:
            return None
        nid, forma = m.group(1), m.group(2)
        if forma:
            nodos[nid] = texto_de_forma(forma)
        else:
            nodos.setdefault(nid, nid)
        return nid

    for linea in lineas:
        linea = linea.split("%%")[0].strip()
        if not linea or re.match(r"^(flowchart|graph|subgraph|end\b|classDef|class |style |linkStyle|click |direction)", linea):
            continue
        linea = RE_FLECHA_TEXTO.sub(lambda m: f"-->|{m.group(2)}|", linea)
        partes = RE_FLECHA.split(linea)
        # split con un grupo de captura: [nodo, etiqueta, nodo, etiqueta, nodo, ...]
        nodos_linea = partes[0::2]
        etiquetas = partes[1::2]
        for grupo in nodos_linea:
            for token in grupo.split("&"):
                registrar(token)
        for i, etiqueta in enumerate(etiquetas):
            origenes = [registrar(t) for t in nodos_linea[i].split("&")]
            destinos = [registrar(t) for t in nodos_linea[i + 1].split("&")]
            for o in origenes:
                for d in destinos:
                    if o and d:
                        aristas.append((o, d, (etiqueta or "").strip()))
    return nodos, aristas


def leer_mindmap(lineas: list[str]) -> tuple[dict, list]:
    nodos, aristas, pila = {}, [], []
    for n, linea in enumerate(lineas):
        if not linea.strip() or linea.strip().startswith("%%") or linea.strip().startswith("::"):
            continue
        sangria = len(linea) - len(linea.lstrip())
        contenido = linea.strip()
        m = re.match(r"^([A-Za-z0-9_]*)\s*" + FORMA_NODO + r"\s*$", contenido)
        texto = texto_de_forma(m.group(2)) if m else contenido
        nid = f"n{n}"
        nodos[nid] = texto
        while pila and pila[-1][0] >= sangria:
            pila.pop()
        if pila:
            aristas.append((pila[-1][1], nid, ""))
        pila.append((sangria, nid))
    return nodos, aristas


def leer_secuencia(lineas: list[str]) -> tuple[dict, list]:
    nodos, aristas = {}, []
    re_participante = re.compile(r"^\s*(?:participant|actor)\s+(\S+)(?:\s+as\s+(.+))?$")
    re_mensaje = re.compile(r"^\s*([^-\s][^-]*?)\s*(?:-{1,2}>{1,2}|-{1,2}x|-{1,2}\))\s*[+-]?\s*([^:]+?)\s*:\s*(.*)$")
    for linea in lineas:
        m = re_participante.match(linea)
        if m:
            nodos[m.group(1)] = (m.group(2) or m.group(1)).strip()
            continue
        m = re_mensaje.match(linea)
        if m:
            o, d, etiqueta = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
            nodos.setdefault(o, o)
            nodos.setdefault(d, d)
            aristas.append((o, d, etiqueta))
            if etiqueta:
                nodos[f"mensaje_{len(aristas)}"] = etiqueta  # solo para emparejar conceptos
    return nodos, aristas


def leer_mermaid(codigo: str) -> tuple[str, dict, list]:
    lineas = [l for l in codigo.replace("\r", "").split("\n")]
    primera = next((l.strip() for l in lineas if l.strip() and not l.strip().startswith("%%")), "")
    if primera.startswith("mindmap"):
        cuerpo = lineas[lineas.index(next(l for l in lineas if l.strip().startswith("mindmap"))) + 1:]
        return "mindmap", *leer_mindmap(cuerpo)
    if primera.startswith("sequenceDiagram"):
        return "sequenceDiagram", *leer_secuencia(lineas[1:])
    return "flowchart", *leer_flowchart(lineas)


# ---------------------------------------------------------------- tipos de relación

TIPOS_CON_SENTIDO = {"causa", "produce", "precede", "transforma_en"}
GRUPOS_EQUIVALENTES = [{"parte_de", "tiene", "tiene_fase"}, {"es_un", "ejemplo_de"}, {"causa", "produce"}]
_DICCIONARIO = None


def mismo_grupo(tipo_a: str | None, tipo_b: str | None) -> bool:
    """True si los dos tipos son iguales o equivalentes (p. ej., parte_de y tiene)."""
    if not tipo_a or not tipo_b:
        return False
    return tipo_a == tipo_b or any(tipo_a in g and tipo_b in g for g in GRUPOS_EQUIVALENTES)


def cargar_diccionario() -> dict:
    global _DICCIONARIO
    if _DICCIONARIO is None:
        ruta = BASE / "corpus/diccionario_tipos.json"
        _DICCIONARIO = json.loads(ruta.read_text(encoding="utf-8"))["raices"] if ruta.exists() else {}
    return _DICCIONARIO


def clasificar_etiqueta(etiqueta: str, diccionario: dict) -> str | None:
    from construir_diccionario_tipos import clasificar
    return clasificar(etiqueta, diccionario)


# ---------------------------------------------------------------- emparejamiento


def emparejar(texto_nodo: str, conceptos: list[dict]) -> tuple[str | None, float]:
    """Devuelve el id del concepto que mejor coincide con el texto del nodo y la puntuación."""
    nodo = normalizar(texto_nodo)
    if not nodo:
        return None, 0.0
    mejor, puntuacion = None, 0.0
    formas_de = {c["id"]: {normalizar(x) for x in [c["etiqueta"], *c.get("sinonimos", [])]} for c in conceptos}
    for c in conceptos:
        otras = set().union(*(v for k, v in formas_de.items() if k != c["id"]))
        for forma in [c["etiqueta"], *c.get("sinonimos", [])]:
            f = normalizar(forma)
            if not f:
                continue
            concepto_en_nodo = re.search(rf"\b{re.escape(f)}\b", nodo)
            nodo_en_concepto = re.search(rf"\b{re.escape(nodo)}\b", f)
            if nodo == f:
                p = 1.0
            elif concepto_en_nodo or (nodo_en_concepto and len(nodo.split()) >= 2 and nodo not in otras):
                # inclusión: se acepta si la forma del concepto está dentro del nodo; si es el nodo
                # el que está dentro de una forma más larga, solo si el nodo tiene al menos dos
                # palabras y no es la forma de otro concepto (un nodo «energía» no se empareja
                # con el concepto «energía solar»)
                p = 0.9 + 0.09 * min(len(f), len(nodo)) / max(len(f), len(nodo))
            else:
                p = SequenceMatcher(None, nodo, f).ratio()
            if p > puntuacion:
                mejor, puntuacion = c["id"], p
    return (mejor, puntuacion) if puntuacion >= UMBRAL_SIMILITUD else (None, puntuacion)


def calcular(texto: dict, codigo: str) -> dict:
    tipo, nodos, aristas = leer_mermaid(codigo)
    conceptos = texto["conceptos"]

    asignacion = {nid: emparejar(etq, conceptos) for nid, etq in nodos.items()}
    c_gen = {cid for cid, _ in asignacion.values() if cid}
    c_ref = {c["id"] for c in conceptos}
    rel_por_par = {tuple(sorted((r["origen"], r["destino"]))): r for r in texto["relaciones"]}
    diccionario = cargar_diccionario()

    detalle, pares_ok, rel_ok = [], set(), set()
    aristas_reales = [(o, d, e) for o, d, e in aristas]
    for o, d, etiqueta in aristas_reales:
        co, cd = asignacion[o][0], asignacion[d][0]
        r = rel_por_par.get(tuple(sorted((co, cd)))) if co and cd and co != cd else None
        nivel1 = r is not None
        nivel2 = nivel1 and (tipo == "mindmap" or r["tipo"] not in TIPOS_CON_SENTIDO
                             or (co, cd) == (r["origen"], r["destino"]))
        tipo_etiqueta = clasificar_etiqueta(etiqueta, diccionario) if etiqueta else None
        evaluable_tipo = bool(nivel2 and r["tipo"] != "se_relaciona_con" and tipo_etiqueta)
        if nivel1:
            pares_ok.add(r["id"])
        if nivel2:
            rel_ok.add(r["id"])
        detalle.append({"origen": nodos[o], "destino": nodos[d], "etiqueta": etiqueta,
                        "concepto_origen": co, "concepto_destino": cd,
                        "relacion": r["id"] if r else None, "tipo_referencia": r["tipo"] if r else None,
                        "tipo_etiqueta": tipo_etiqueta, "correcta_par": nivel1, "correcta": nivel2,
                        "tipo_correcto": mismo_grupo(tipo_etiqueta, r["tipo"]) if evaluable_tipo else None})

    n = len(aristas_reales)
    n_ref = len(texto["relaciones"])
    evaluables = [x for x in detalle if x["tipo_correcto"] is not None]
    return {
        "texto_id": texto["id"],
        "tipo_mermaid": tipo,
        "num_nodos": len([k for k in nodos if not k.startswith("mensaje_")]),
        "num_conexiones": n,
        "cobertura_conceptos": round(len(c_gen & c_ref) / len(c_ref), 4),
        # precisión de conceptos: proporción de nodos del diagrama (sin contar los mensajes de
        # los diagramas de secuencia) que se emparejan con algún concepto de la referencia
        "precision_conceptos": round(sum(1 for k, (cid, _) in asignacion.items()
                                         if cid and not k.startswith("mensaje_"))
                                     / max(1, len([k for k in nodos if not k.startswith("mensaje_")])), 4),
        "cobertura_relaciones": round(len(rel_ok) / n_ref, 4),
        "tasa_relaciones_inventadas": round(sum(1 for x in detalle if not x["correcta"]) / n, 4) if n else None,
        "cobertura_relaciones_par": round(len(pares_ok) / n_ref, 4),
        "tasa_relaciones_inventadas_par": round(sum(1 for x in detalle if not x["correcta_par"]) / n, 4) if n else None,
        "acierto_tipo": round(sum(x["tipo_correcto"] for x in evaluables) / len(evaluables), 4) if evaluables else None,
        "conexiones_tipo_evaluables": len(evaluables),
        "conceptos_omitidos": sorted(c_ref - c_gen),
        "relaciones_omitidas": sorted(r["id"] for r in texto["relaciones"] if r["id"] not in rel_ok),
        "nodos_sin_emparejar": sorted(nodos[k] for k, (cid, _) in asignacion.items()
                                      if not cid and not k.startswith("mensaje_")),
        "conexiones": detalle,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--texto", required=True, help="id del texto del corpus (p. ej., T01)")
    parser.add_argument("--diagrama", required=True, help="archivo con el código Mermaid")
    parser.add_argument("--corpus", default=str(BASE / "corpus/corpus_eso_v1.json"))
    parser.add_argument("--json", action="store_true", help="mostrar el resultado completo en JSON")
    args = parser.parse_args()

    corpus = json.loads(Path(args.corpus).read_text(encoding="utf-8"))
    texto = next((t for t in corpus["textos"] if t["id"] == args.texto), None)
    if texto is None:
        print(f"No existe el texto {args.texto} en el corpus", file=sys.stderr)
        return 1
    resultado = calcular(texto, Path(args.diagrama).read_text(encoding="utf-8"))

    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 0
    print(f"Texto {resultado['texto_id']} · diagrama {resultado['tipo_mermaid']} · "
          f"{resultado['num_nodos']} nodos · {resultado['num_conexiones']} conexiones")
    print(f"  Cobertura de conceptos:      {resultado['cobertura_conceptos']:.2%}")
    print(f"  Cobertura de relaciones:     {resultado['cobertura_relaciones']:.2%} "
          f"(solo el par, sin sentido: {resultado['cobertura_relaciones_par']:.2%})")
    if resultado["acierto_tipo"] is not None:
        print(f"  Acierto del tipo de relación: {resultado['acierto_tipo']:.2%} "
              f"({resultado['conexiones_tipo_evaluables']} conexiones evaluables)")
    tasa = resultado["tasa_relaciones_inventadas"]
    print(f"  Tasa de relaciones inventadas: {tasa:.2%}" if tasa is not None else "  Sin conexiones")
    print(f"  Conceptos omitidos: {', '.join(resultado['conceptos_omitidos']) or 'ninguno'}")
    print(f"  Nodos sin emparejar: {', '.join(resultado['nodos_sin_emparejar']) or 'ninguno'}")
    for c in resultado["conexiones"]:
        if not c["correcta"]:
            print(f"  Conexión no respaldada por la referencia: {c['origen']} → {c['destino']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
