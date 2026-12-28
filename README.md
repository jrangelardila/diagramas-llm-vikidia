# diagramas-llm-vikidia

Corpus, código y resultados para generar **diagramas educativos** (mapas conceptuales, esquemas jerárquicos, diagramas de flujo y de secuencia) a partir de **textos escolares divulgativos** con **modelos de lenguaje compactos ejecutados en local** (Ollama), y para evaluar su calidad de forma automática.

Es el material del Trabajo Fin de Máster *«Visual Thinking educativo con modelos de lenguaje compactos: generación automática de diagramas a partir de textos escolares divulgativos y evaluación de su corrección estructural, su fidelidad y su utilidad didáctica»* (Máster en Inteligencia Artificial, UNIR, 2026).

---

## Qué puedes hacer con este repositorio

| Si quieres… | Usa… |
|---|---|
| Disponer de un **corpus en español** de textos escolares anotados con sus conceptos y relaciones | `persona2_corpus_evaluacion/corpus/corpus_eso_v1.json` |
| **Medir la fidelidad** de un diagrama Mermaid frente al texto del que sale | `persona2_corpus_evaluacion/scripts/metricas_fidelidad.py` |
| Evaluar **un lote** de diagramas generados por varios modelos | `persona2_corpus_evaluacion/scripts/evaluar_lote.py` |
| **Reproducir** las tablas y contrastes estadísticos del TFM | `analizar_experimento.py`, `analizar_rubrica_24.py`, `comparar_corrida_cuatro_textos.py` |
| Consultar los **diagramas generados** y las respuestas de los modelos | `persona1_diagramas/experimento_24/resultados/` y `persona1_diagramas/ejecucion final/` |
| Ver cómo se **generaron** los diagramas (instrucciones y automatización con Ollama) | `persona1_diagramas/generador/` |

---

## Cómo funciona, en resumen

1. **Corpus.** Se tomaron 146 textos de [Vikidia](https://es.vikidia.org), la enciclopedia para jóvenes. Son de cuatro materias: Biología y Geología, Física y Química, Geografía e Historia, y Tecnología y Digitalización. Los autores anotaron en cada texto sus conceptos y las relaciones entre ellos, y cada elemento lleva la cita literal del texto que lo justifica. Esa anotación es la **referencia**.
2. **Generación.** Cada modelo procesa el texto en dos pasos:
   - primero extrae una estructura intermedia en JSON con conceptos y relaciones;
   - después la convierte en código **Mermaid**.

   Si el diagrama no se dibuja, el sistema intenta repararlo hasta dos veces.
3. **Evaluación automática.** Cada diagrama se compara con la referencia mediante varias medidas:
   - **validez:** si se dibuja;
   - **cobertura de conceptos y de relaciones;**
   - **acierto del tipo de relación;**
   - **tasa de relaciones no respaldadas por la referencia.**
4. **Evaluación humana.** Los dos autores puntuaron los diagramas válidos con una rúbrica. Las puntuaciones se acordaron por consenso en reuniones.

Modelos evaluados (todos cuantizados en Q4_K_M):

| Modelo | Etiqueta de Ollama |
|---|---|
| Qwen3 4B Instruct 2507 | `qwen3:4b-instruct-2507-q4_K_M` |
| Qwen3 8B | `qwen3:8b-q4_K_M` |
| Gemma 4 E2B | `gemma4:e2b-it-q4_K_M` |
| Phi-4-mini 3.8B | `phi4-mini:3.8b-q4_K_M` |
| Llama 3.1 8B Instruct | `llama3.1:8b-instruct-q4_K_M` |
| Mistral 7B Instruct v0.3 | `mistral:7b-instruct-v0.3-q4_K_M` |

Los *digest* exactos de cada modelo están en [`DEPENDENCIAS.md`](DEPENDENCIAS.md).

---

## Resultados principales

**Ejecución principal:** 24 textos, 40 combinaciones de texto y tipo de diagrama, 6 modelos, 240 diagramas.

| Modelo | Válidos al final | Cobertura de conceptos | Cobertura de relaciones | Segundos por caso |
|---|---|---|---|---|
| Qwen3 4B | 38/40 | 0,70 | 0,33 | 73 |
| Qwen3 8B | 38/40 | 0,66 | 0,34 | 130 |
| Gemma 4 E2B | 34/40 | 0,57 | 0,26 | 53 |
| Phi-4-mini | 26/40 | 0,33 | 0,13 | 64 |
| Mistral 7B | 26/40 | 0,36 | 0,15 | 95 |
| Llama 3.1 8B | 17/40 | 0,26 | 0,13 | 137 |
| **Total** | **179/240** | **0,48** | **0,22** | **92** |

Las coberturas incluyen los diagramas no válidos, que cuentan como cero. Los intervalos de confianza y los contrastes estadísticos están en `persona2_corpus_evaluacion/resultados/experimento_24/resumen.md`.

**Ejecución complementaria:** 36 casos de 4 textos, con un generador corregido. Los diagramas válidos pasaron de 25 a 33 y la cobertura global de relaciones subió de 0,20 a 0,37. Llama 3.1 fue el modelo que más mejoró: de 1 a 5 diagramas válidos de 6. El detalle está en `persona2_corpus_evaluacion/resultados/corrida_cuatro_textos/resumen.md`.

---

## Estructura del repositorio

```
diagramas-llm-vikidia/
├── LICENSE                      Licencia CC BY-SA 3.0
├── DEPENDENCIAS.md              Versiones de software y digest de los modelos
├── requirements.txt             Paquetes de Python para el análisis
│
├── persona1_diagramas/          GENERACIÓN DE DIAGRAMAS
│   ├── generador/
│   │   ├── ejecutar_evaluacion.ps1         Lanzador para Windows (PowerShell)
│   │   ├── inputs/corpus_eso_v2.json       Copia del corpus que recibió el generador
│   │   ├── inputs/corpus.schema.json
│   │   └── work/
│   │       ├── automatizar_experimento_tfm.py   Llama a Ollama, repara y dibuja
│   │       ├── automatizacion_utils.py
│   │       ├── monitor_sistema_windows.py       Mide CPU, RAM y GPU
│   │       ├── renderizar_mermaid.ps1           Convierte .mmd en .png con mermaid-cli
│   │       └── prompts/                         Instrucciones a los modelos
│   ├── experimento_24/
│   │   ├── seleccion_24_textos.json        Los 24 textos del experimento
│   │   └── resultados/run_final_20261203_085952/   Ejecución principal (240 casos)
│   └── ejecucion final/
│       ├── run_four_texts.mjs              Generador de la ejecución complementaria (Node.js)
│       ├── prompts/                        Instrucciones de la ejecución complementaria
│       └── run_cuatro_20261221T190345Z/    Ejecución complementaria (36 casos)
│
└── persona2_corpus_evaluacion/  CORPUS Y EVALUACIÓN
    ├── corpus/
    │   ├── corpus_eso_v1.json       Corpus completo (146 textos con su referencia)
    │   ├── corpus.schema.json       Esquema JSON del corpus
    │   ├── anotaciones.json         Conceptos y relaciones de cada texto
    │   ├── seleccion_textos.json    Artículo, revisión y párrafos de cada texto
    │   └── diccionario_tipos.json   Traduce etiquetas de flechas a tipos de relación
    ├── fuentes/                     Copia congelada de las respuestas de la API de Vikidia
    ├── ejemplos/                    Tres diagramas de ejemplo (los usan las pruebas)
    ├── evaluacion_rubrica_24/       Hojas de la rúbrica de cada autor y consenso
    ├── resultados/
    │   ├── experimento_24/          Métricas, contrastes y rúbrica de la ejecución principal
    │   └── corrida_cuatro_textos/   Comparación con la ejecución complementaria
    └── scripts/                     Construcción, validación, métricas y análisis
```

Cada ejecución del generador (`run_*`) tiene la misma organización:

| Carpeta o archivo | Contenido |
|---|---|
| `configuracion.json` | Modelos, parámetros, semillas y huellas SHA-256 de corpus, instrucciones y código |
| `resultados.csv` | Una fila por caso: validez, reparaciones, tiempos, tokens y recursos |
| `estructura_original/` | JSON intermedio que devolvió el modelo (conceptos y relaciones) |
| `respuestas_mermaid/` | Respuesta completa del modelo al pedirle el diagrama |
| `mermaid_original/` | Código Mermaid extraído de esa respuesta |
| `respuestas_reparacion/`, `mermaid_reparado/` | Intentos de reparación, si los hubo |
| `renderizados/` | Imagen PNG de cada diagrama válido |
| `errores/` | Mensajes de error del dibujo |
| `resumen_corrida.md` | Resumen de la ejecución |

Los archivos se nombran así: `<texto>_<tipo>_<modelo>_rep<n>[_reparado<k>]`, por ejemplo `T12_mapa_conceptual_qwen3_4b-instruct-2507-q4_K_M_rep1.mmd`.

> Las rutas de `resultados.csv` son las del equipo Windows donde se ejecutó (`C:\Users\…`). Los scripts de análisis solo usan las dos últimas partes de cada ruta, la carpeta y el archivo, y las buscan dentro de la carpeta de la ejecución. Por eso funcionan en cualquier equipo.

---

## Requisitos

**Para usar el corpus y reproducir el análisis**, en cualquier sistema operativo:
- Python 3. Se probó con la versión 3.15.2.
- Los paquetes de `requirements.txt`: NumPy, SciPy, openpyxl y jsonschema.

**Para generar diagramas nuevos**, solo en Windows:
- Windows 11 con PowerShell;
- Python 3.10 o posterior;
- [Ollama](https://ollama.com) y los seis modelos;
- [mermaid-cli](https://github.com/mermaid-js/mermaid-cli) (`mmdc`), con Node.js;
- una GPU NVIDIA con `nvidia-smi`. Es opcional y solo sirve para medir la GPU.

Las versiones exactas están en [`DEPENDENCIAS.md`](DEPENDENCIAS.md).

---

## Inicio rápido

```bash
git clone https://github.com/jrangelardila/diagramas-llm-vikidia.git
cd diagramas-llm-vikidia

# Entorno virtual e instalación de paquetes
python3 -m venv .venv
source .venv/bin/activate          # En Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Todos los scripts se ejecutan desde esta carpeta
cd persona2_corpus_evaluacion

python3 scripts/pruebas.py         # → «Todas las pruebas superadas»
python3 scripts/validar_corpus.py  # → «Resultado: 0 errores, 0 avisos»
```

En Windows, escribe `python` en lugar de `python3`.

### Evaluar un diagrama

```bash
python3 scripts/metricas_fidelidad.py --texto T01 --diagrama ejemplos/T01_flujo_ejemplo.mmd
```

```
Texto T01 · diagrama flowchart · 10 nodos · 10 conexiones
  Cobertura de conceptos:      69.23%
  Cobertura de relaciones:     50.00% (solo el par, sin sentido: 50.00%)
  Acierto del tipo de relación: 100.00% (5 conexiones evaluables)
  Tasa de relaciones inventadas: 20.00%
  Conceptos omitidos: C02, C11, C12, C13
  Nodos sin emparejar: Raíces
  Conexión no respaldada por la referencia: Clorofila → Fase luminosa
  ...
```

Con `--json` el resultado sale completo, en formato JSON. Puedes evaluar cualquier diagrama Mermaid de tipo `flowchart`/`graph`, `mindmap` o `sequenceDiagram` contra cualquiera de los 146 textos (`T01` a `T146`).

---

## El corpus

`corpus/corpus_eso_v1.json` contiene los metadatos (`metadatos`) y una lista de textos (`textos`). Cada texto tiene esta forma:

```jsonc
{
  "id": "T12",
  "titulo": "Microorganismo",
  "materia": "Biología y Geología",
  "curso_propuesto": "1.º ESO",
  "url_fuente": "https://es.vikidia.org/w/index.php?oldid=…",   // revisión exacta del artículo
  "texto": "…",
  "num_palabras": 187,
  "conceptos": [
    { "id": "C01", "etiqueta": "microorganismo", "sinonimos": ["microbio"],
      "evidencia": "cita literal del texto" }
  ],
  "relaciones": [
    { "id": "R01", "origen": "C01", "tipo": "es_un", "destino": "C02",
      "etiqueta": "es un", "evidencia": "cita literal del texto" }
  ],
  "secuencia": [],                         // pasos ordenados, si el texto los tiene
  "diagramas_esperados": ["mapa_conceptual", "esquema_jerarquico"],
  "diagrama_recomendado": "mapa_conceptual",
  "conjunto": "evaluacion",                // o "desarrollo"
  "validacion": { "estado": "…", "validadores": [], "observaciones": "…" }
}
```

En el ejemplo, los valores como `187` o `microbio` son ilustrativos y no los datos reales de T12. Los nombres de los campos sí son los reales.

| Dato | Valor |
|---|---|
| Textos | 146: 120 de evaluación y 26 de desarrollo, usados para preparar las instrucciones |
| Materias | Geografía e Historia (39), Biología y Geología (38), Tecnología y Digitalización (35), Física y Química (34) |
| Conceptos / relaciones | 1963 / 1948 |
| Tipos de relación | 14: `se_relaciona_con` (600), `es_un` (235), `parte_de` (179), `ubicado_en` (164), `tiene` (140), `causa` (131), `ejemplo_de` (113), `produce` (107), `utiliza` (106), `precede` (65), `transforma_en` (48), `realiza` (31), `no_tiene` (15), `tiene_fase` (14) |
| Diagramas esperados | Mapa conceptual (146), esquema jerárquico (41), flujo (38), secuencia (15) |

**Estado de la referencia:**
- Los 24 textos del experimento (`experimento_24/seleccion_24_textos.json`) los revisaron juntos los dos autores, que ajustaron la referencia por consenso (`validacion.estado = "revisado_consenso_autores"`).
- Los otros 122 conservan la anotación inicial, sin revisión externa (`"pendiente"`).

**Sobre el curso:** el campo `curso_propuesto` usa los cursos de la ESO española. En el TFM se aplicó a 7.º–10.º grado del bachillerato colombiano, con la equivalencia aproximada 1.º ESO ≈ 7.º grado, …, 4.º ESO ≈ 10.º grado.

### Cargar el corpus en Python

```python
import json

corpus = json.load(open("persona2_corpus_evaluacion/corpus/corpus_eso_v1.json", encoding="utf-8"))
textos = {t["id"]: t for t in corpus["textos"]}

t = textos["T12"]
print(t["titulo"], "-", len(t["conceptos"]), "conceptos,", len(t["relaciones"]), "relaciones")
for r in t["relaciones"][:3]:
    print(r["origen"], r["tipo"], r["destino"], "←", r["evidencia"])
```

### Reconstruir el corpus desde las fuentes

```bash
python3 scripts/construir_corpus.py               # usa la copia congelada de fuentes/
python3 scripts/construir_corpus.py --descargar   # vuelve a descargar de Vikidia
python3 scripts/validar_corpus.py
```

Sin `--descargar`, el resultado es idéntico al `corpus_eso_v1.json` publicado. Con `--descargar`, el script pide a Vikidia las mismas revisiones (`oldid`) de cada artículo.

---

## Reproducir el análisis del TFM

Todos los comandos se ejecutan desde `persona2_corpus_evaluacion/`.

```bash
# 1. Ejecución principal: validez, métricas, intervalos de confianza y contrastes
python3 scripts/analizar_experimento.py "../persona1_diagramas/experimento_24/resultados/run_final_20261203_085952"
#    → resultados/experimento_24/metricas_por_diagrama.csv, resumen.json, resumen.md

# 2. Rúbrica de los autores: acuerdo, consenso y relación con las métricas automáticas
python3 scripts/analizar_rubrica_24.py
#    → resultados/experimento_24/rubrica_*.csv y seleccion_fase3.csv

# 3. Comparación con la ejecución complementaria (36 casos)
python3 scripts/comparar_corrida_cuatro_textos.py
#    → resultados/corrida_cuatro_textos/comparacion_por_caso.csv, resumen.md
```

Los tres scripts reproducen **byte a byte** los archivos de `resultados/`. La semilla del *bootstrap* está fijada (`--semilla 2026`, 5000 remuestreos). Para comprobarlo, ejecuta los scripts y luego `git status`: no debería aparecer ningún archivo modificado.

| Contraste | Prueba |
|---|---|
| Validez entre modelos | Q de Cochran, con comparaciones por pares de McNemar y corrección de Holm |
| Coberturas entre modelos | Friedman con W de Kendall, y Wilcoxon por pares (correlación biserial de rangos) con corrección de Holm |
| Intervalos de confianza al 95 % | *Bootstrap* que remuestrea textos (conglomerados) |
| Rúbrica frente a métricas | Correlación de Spearman |

### Evaluar tus propios diagramas

Organiza los archivos `.mmd` así:

```
mis_generaciones/
├── modelo-a/
│   ├── T01_flujo_1.mmd
│   └── T04_esquema_jerarquico_1.mmd
└── modelo-b/
    └── T07_secuencia_1.mmd
```

El patrón es `<texto>_<tipo>[_<repetición>].mmd`, con tipo `flujo`, `secuencia`, `mapa_conceptual` o `esquema_jerarquico`. Después ejecuta:

```bash
python3 scripts/evaluar_lote.py mis_generaciones --salida resultados/mis_metricas.csv
```

---

## Generar diagramas nuevos (Windows)

```powershell
# 1. Descargar los modelos
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama pull qwen3:8b-q4_K_M
ollama pull gemma4:e2b-it-q4_K_M
ollama pull phi4-mini:3.8b-q4_K_M
ollama pull llama3.1:8b-instruct-q4_K_M
ollama pull mistral:7b-instruct-v0.3-q4_K_M

# 2. Instalar mermaid-cli
npm install -g @mermaid-js/mermaid-cli

# 3. Lanzar la generación
cd persona1_diagramas\generador
.\ejecutar_evaluacion.ps1                                # los seis modelos
.\ejecutar_evaluacion.ps1 -Models 'qwen3:8b-q4_K_M'      # solo un modelo
.\ejecutar_evaluacion.ps1 -Resume <carpeta_de_la_corrida> # continuar una corrida interrumpida
```

El lanzador pide escribir `EJECUTAR` antes de empezar. Su protocolo es **completo**: 120 textos de evaluación × 3 repeticiones, es decir, 3528 generaciones con los seis modelos. Puede tardar muchas horas.

Parámetros de generación: temperatura 0,2, *top-p* 0,9, contexto de 8192 tokens, máximo de 2048 tokens por llamada, `think=false` y hasta dos reparaciones.

---

## Limitaciones de reproducibilidad

Conviene conocerlas antes de reutilizar el material:

- **Generador de la ejecución principal.** Las huellas SHA-256 del generador y de sus utilidades guardadas en `generador/work/` no coinciden con las que registró la ejecución (`cf69f687…` y `3afb6564…` en `configuracion.json`). Además, el lanzador publicado solo ejecuta el protocolo completo (120 textos × 3), no el de 24 textos con una repetición. Las instrucciones y el corpus sí coinciden con lo registrado. Por eso los **resultados** son verificables, y el análisis se reproduce exactamente a partir de ellos, pero la **generación** no se puede repetir idéntica con este código.
- **Generador de la ejecución complementaria.** Se hizo con un script distinto, `ejecucion final/run_four_texts.mjs`, cuya huella coincide con la registrada (SHA-256 `2140c032…`). También coinciden sus instrucciones (`extraer_estructura`, `mapa_conceptual` y `esquema_jerarquico` de `ejecucion final/prompts/`), el corpus corregido (`corpus_eso_v1.json`) y el esquema. Está escrito para Windows: llama a `mmdc.cmd` desde PowerShell y espera, junto a él, `inputs/corpus_eso_v1_corregido.json`, `inputs/corpus.schema.json`, `work/prompts/` y `puppeteer_config.json`. Para volver a ejecutarlo hay que reproducir esa estructura de carpetas sin modificar el script, porque cualquier cambio altera su huella. Tres diagramas de esa ejecución se construyeron después a partir del JSON intermedio; no son salidas del modelo y el análisis los cuenta como no válidos.
- **Versión de la referencia.** El generador recibió `corpus_eso_v2.json`, una copia del corpus anterior a la revisión por consenso. El análisis usa la referencia revisada (`corpus_eso_v1.json`, que solo cambia siete relaciones de cuatro textos). Ninguna conclusión estadística cambia por ello.
- **No determinismo.** Aun con la misma semilla y temperatura baja, Ollama puede dar salidas distintas en otro equipo, con otra versión o con otra GPU.
- **Recursos.** Los tiempos, la memoria y la energía se midieron en un único portátil, con una RTX 4060 Laptop de 8 GB y 32 GB de RAM. La memoria de vídeo registrada para Gemma 4 E2B no es fiable y no se usa.
- **Scripts que necesitan archivos no incluidos.** Algunos scripts sirvieron para preparar materiales intermedios y dependen de archivos que no forman parte de este repositorio. No son necesarios para reproducir los resultados:

  | Script | Archivo que necesita |
  |---|---|
  | `buscar_candidatos.py` | La lista de títulos candidatos. Su resultado ya está congelado en `fuentes/`. |
  | `completar_evaluacion_24.py` | La hoja de evaluación original. |
  | `acuerdo_krippendorff.py` y `preparar_revision_referencia.py` | La validación independiente de la referencia, que se planificó pero no se llevó a cabo. |
  | `exportar_para_formulario.py` y `preparar_hoja_rubrica.py` | Ninguno: crean materiales para formularios y hojas de rúbrica. |

---

## Licencia

Todo el repositorio se distribuye bajo **[Creative Commons Reconocimiento-CompartirIgual 3.0](https://creativecommons.org/licenses/by-sa/3.0/deed.es) (CC BY-SA 3.0)**. Incluye el código, las instrucciones, el corpus, las anotaciones y los resultados. El texto completo está en [`LICENSE`](LICENSE).

Puedes copiar, modificar y redistribuir el material, también con fines comerciales, con dos condiciones:
- **Reconocimiento:** cita a los autores y la procedencia de los textos.
- **Compartir igual:** distribuye lo que derives con la misma licencia.

Los textos del corpus proceden de **Vikidia** y son obra de sus colaboradores, que los publican con la misma licencia. Cada texto conserva en `url_fuente` el enlace a la revisión exacta del artículo.

Los modelos tienen sus propias licencias. Qwen3, Gemma 4 y Mistral usan Apache 2.0, y Phi-4-mini, MIT. La licencia comunitaria de **Llama 3.1** prohíbe usar sus salidas para mejorar otros modelos de lenguaje que no sean Llama. Tenlo en cuenta si reutilizas los diagramas generados por ese modelo.

---

## Cómo citar

```bibtex
@mastersthesis{rangel_gonzalez_2026,
  author = {Rangel Ardila, Jhon Edinson and Gonzalez Florez, Fabian Ricardo},
  title  = {Visual Thinking educativo con modelos de lenguaje compactos: generación automática
            de diagramas a partir de textos escolares divulgativos y evaluación de su corrección
            estructural, su fidelidad y su utilidad didáctica},
  school = {Universidad Internacional de La Rioja (UNIR)},
  type   = {Trabajo Fin de Máster, Máster en Inteligencia Artificial},
  year   = {2026}
}
```

## Autores

- **Jhon Edinson Rangel Ardila:** corpus, anotación y evaluación (`persona2_corpus_evaluacion/`).
- **Fabian Ricardo Gonzalez Florez:** modelos, instrucciones y generador de diagramas (`persona1_diagramas/`).
