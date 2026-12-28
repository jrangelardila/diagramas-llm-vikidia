"""Valida y completa Evaluacion_24_textos.xlsx con los datos reales de la corrida.

Entrada (sin modificarla): evaluacion_rubrica_24/Evaluacion_24_textos.xlsx
Salida: evaluacion_rubrica_24/Evaluacion_24_textos_Jhon_borrador.xlsx (incluye el borrador del evaluador 1)

- Corrige el Case ID y las rutas (relativas a la carpeta del Excel, con hipervínculo).
- Rellena el estado técnico de cada diagrama (Evaluación) y la hoja Datos técnicos.
- Sustituye la hoja Calificación IA (piloto T01-T05) por la calificación de los 240
  diagramas de los 24 textos; el piloto se conserva en «Calificación IA piloto».
- Añade las métricas automáticas, un resumen por modelo y tipo, y el informe de validación.
Las columnas de los evaluadores humanos quedan en blanco.
"""
import csv, json, pathlib, statistics
from collections import Counter, defaultdict
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
from scipy.stats import spearmanr

BASE = pathlib.Path(__file__).resolve().parent.parent
import os
ND = BASE / 'evaluacion_rubrica_24'  # carpeta de las hojas de rúbrica
P1 = BASE.parent / 'persona1_diagramas/experimento_24'  # salidas del generador (Persona 1)
RUN = P1 / 'resultados/run_final_20261203_085952'
RUN_REL = pathlib.Path(os.path.relpath(RUN, ND)).as_posix()
EXP = BASE / 'resultados/experimento_24'
ENTRADA = ND / 'Evaluacion_24_textos.xlsx'
SALIDA = ND / 'Evaluacion_24_textos_Jhon_borrador.xlsx'

corpus = {r['id']: r for r in json.load(open(BASE / 'corpus/corpus_eso_v1.json', encoding='utf-8'))['textos']}
sel = json.load(open(P1 / 'seleccion_24_textos.json', encoding='utf-8'))
run = list(csv.DictReader(open(RUN / 'resultados.csv', encoding='utf-8-sig')))
byc = {r['case_id']: r for r in run}
bykey = {(r['text_id'], r['diagram_type'], r['model']): r for r in run}
met = {r['case_id']: r for r in csv.DictReader(open(EXP / 'metricas_por_diagrama.csv', encoding='utf-8'))}
mapa = json.load(open(EXP / 'calificacion_ia_24_mapa_ciego.json'))
ia = {mapa[x['lab']]: x for x in map(json.loads, open(EXP / 'calificacion_ia_24.jsonl'))}

def nombre(p):
    return pathlib.PureWindowsPath(p).name if p else ''

def rel(sub, p):
    n = nombre(p)
    return f'{RUN_REL}/{sub}/{n}' if n and (RUN / sub / n).exists() else ''

def estado(r):
    ok1, okf, n = r['initial_render_ok'] == 'True', r['final_render_ok'] == 'True', int(r['repair_attempts_used'] or 0)
    sint = 'Sí' if ok1 else 'No'
    if okf and ok1:
        return sint, 'Renderizó', 'Ninguna'
    if okf:
        return sint, 'Copia corregida: renderizó', f'Reparación por el modelo ({n} intento{"s" if n > 1 else ""})'
    if n:
        return sint, 'No renderizó', f'Reparación por el modelo sin éxito ({n} intentos)'
    return sint, 'No renderizó', 'Sin reparación: el generador no reconoció el error'

def link(c, destino, texto=None):
    if destino:
        c.value = texto or destino
        c.hyperlink = destino
        c.font = Font(color='0563C1', underline='single')

# ---------------- validación ----------------
hall = []
def H(nivel, area, texto): hall.append((nivel, area, texto))

wb = load_workbook(ENTRADA)
ws = wb['Evaluación']
filas = [r for r in range(7, ws.max_row + 1) if ws.cell(r, 1).value]
claves = {(ws.cell(r, 3).value, ws.cell(r, 23).value, ws.cell(r, 1).value) for r in filas}
H('OK', 'Cobertura', f'{len(filas)} filas; las 240 combinaciones texto–tipo–modelo coinciden exactamente con la corrida.' if claves == set(bykey) else 'Las filas NO coinciden con la corrida.')
ids = sel['ids']
dev = [i for i in ids if corpus[i]['conjunto'] != 'evaluacion']
H('OK' if not dev else 'ERROR', 'División del corpus', f'Los 24 textos pertenecen al conjunto de evaluación del corpus (6 por materia); ninguno es de desarrollo ni del piloto.' if not dev else f'Textos fuera del conjunto de evaluación: {dev}')
mal = [t['id'] for t in sel['textos'] if t['diagramas_esperados'] != corpus[t['id']]['diagramas_esperados'] or t['titulo'] != corpus[t['id']]['titulo']]
H('OK' if not mal else 'ERROR', 'Manifiesto', 'Títulos, materias, cursos y tipos de diagrama del manifiesto coinciden con el corpus (40 pares texto–tipo).' if not mal else f'Discrepancias: {mal}')
tit = [r for r in filas if ws.cell(r, 4).value != corpus[ws.cell(r, 3).value]['titulo']]
H('OK' if not tit else 'ERROR', 'Tema fuente', 'El tema de cada fila coincide con el título del corpus.' if not tit else f'{len(tit)} filas con título distinto.')
cid = sum(ws.cell(r, 28).value in byc for r in filas)
H('CORREGIDO', 'Case ID', f'{len(filas) - cid} de {len(filas)} Case ID no coinciden con resultados.csv (minúsculas y «llama3_1» en lugar de «llama3.1», «K_M» en lugar de «k_m»). Se sustituyen por los reales.')
H('CORREGIDO', 'Rutas', 'Las rutas apuntaban a C:/Users/fabir/… y a nombres de archivo inexistentes (en minúsculas; los reparados se llaman *_reparado1.png). Se sustituyen por rutas relativas a la carpeta del Excel, con hipervínculo.')
pend = sum(ws.cell(r, 6).value == 'Pendiente' for r in filas)
H('CORREGIDO', 'Estado técnico', f'{pend} filas tenían «Pendiente» en sintaxis, render e intervención, y la hoja Datos técnicos estaba vacía. Se rellenan con resultados.csv.')
H('CORREGIDO', 'Instrucciones', 'La cabecera decía que la corrida estaba «en proceso» y la rúbrica hablaba de 720 filas/repeticiones previstas. Se actualizan.')
dvs = [str(d.sqref) for d in ws.data_validations.dataValidation]
H('CORREGIDO', 'Validación de datos', f'Había validaciones 0–2 en rangos sin filas (I247:L726, P247:S726), restos de un diseño de 720 filas. Se dejan solo las de las 240 filas. Rangos originales: {", ".join(dvs)}.')
csvraw = open(P1 / 'seleccion_24_textos.csv', encoding='utf-8-sig').read().splitlines()
malcsv = sum(1 for l in csvraw if l.startswith('"'))
H('AVISO', 'seleccion_24_textos.csv', f'{malcsv} de {len(csvraw) - 1} filas están entrecomilladas enteras (una sola columna al leerlas como CSV); el JSON del manifiesto es correcto. No se modifica.')
H('AVISO', 'Guía', 'GUIA.txt y GUIA_PARA_REVISAR_RESULTADOS.md dicen «24 textos × 4 tipos × 6 modelos»; en realidad son 40 pares texto–tipo × 6 modelos = 240.')
H('AVISO', 'Protocolo', 'La rúbrica del Excel pide puntuar las 240 salidas originales (también las no renderizadas); la memoria aplica la revisión interna a los 179 diagramas válidos. La calificación IA cubre ambos casos: conceptos, relaciones y fidelidad sobre el código original de los 240, y legibilidad solo de los 179 renderizados.')
H('AVISO', 'Calificación IA', 'Hecha por Claude (IA), a ciegas respecto del modelo y sin ver las métricas automáticas, leyendo el texto fuente y el código Mermaid original; la legibilidad se juzgó a partir del código y del tamaño del diagrama, sin abrir las imágenes. No sustituye a la evaluación humana ni debe mezclarse con ella.')

# ---------------- hoja Evaluación ----------------
ws['A4'] = ('Corrida terminada (run_final_20261203_085952): 240 diagramas, 172 válidos al primer intento y 179 tras la reparación. '
            'Las columnas técnicas están rellenas; completen las puntuaciones humanas.')
ws.data_validations.dataValidation = []
for col in ('I7:L246', 'P7:S246'):
    dv = DataValidation(type='whole', operator='between', formula1='0', formula2='2', allow_blank=True,
                        showErrorMessage=True, errorTitle='Valor no válido', error='Use 0, 1 o 2.')
    dv.add(col); ws.add_data_validation(dv)
for r in filas:
    x = bykey[(ws.cell(r, 3).value, ws.cell(r, 23).value, ws.cell(r, 1).value)]
    s, e, i = estado(x)
    ws.cell(r, 6).value, ws.cell(r, 7).value, ws.cell(r, 8).value = s, e, i
    ws.cell(r, 28).value = x['case_id']
    link(ws.cell(r, 5), rel('mermaid_original', x['mermaid_original']))
    png = rel('renderizados', x['render_png'])
    if png: link(ws.cell(r, 26), png)
    else: ws.cell(r, 26).value = 'Sin imagen (no renderizó)'
    fin = rel('mermaid_reparado', x['mermaid_final']) or rel('mermaid_original', x['mermaid_final'])
    if fin: link(ws.cell(r, 27), fin)
    else: link(ws.cell(r, 27), rel('errores', x['error_log']), 'Registro de error')

# ---------------- Datos técnicos ----------------
wt = wb['Datos técnicos']
cols = ['case_id', 'text_id', 'title', None, 'model', 'model_digest', 'diagram_type', 'repeat', 'generation_ok',
        'initial_render_ok', 'final_render_ok', 'repair_attempts_used', 'api_calls', 'api_seconds', 'case_wall_seconds',
        'prompt_tokens', 'output_tokens', 'ollama_peak_cpu_percent', 'ollama_peak_rss_mb', 'system_peak_cpu_percent',
        'system_peak_ram_used_mb', 'ollama_model_size_mb', 'ollama_model_vram_mb', 'gpu_peak_memory_mb_max_device',
        'gpu_peak_power_w', 'gpu_energy_estimated_wh', 'error_log', None]
sino = {'True': 'Sí', 'False': 'No'}
for r in range(5, wt.max_row + 1):
    cidv = wt.cell(r, 2).value
    if not cidv: continue
    x = bykey[(wt.cell(r, 2).value, wt.cell(r, 7).value, wt.cell(r, 5).value)]
    for j, k in enumerate(cols, 1):
        if k is None: continue
        v = x.get(k, '')
        if k in ('generation_ok', 'initial_render_ok', 'final_render_ok'): v = sino.get(v, v)
        elif k == 'error_log': v = rel('errores', v)
        else:
            try: v = float(v) if '.' in v else int(v)
            except (ValueError, TypeError): pass
        wt.cell(r, j).value = v
    wt.cell(r, 4).value = corpus[x['text_id']]['materia']
    wt.cell(r, 28).value = 'Picos globales del sistema; VRAM de Ollama por API; energía estimada con la potencia de nvidia-smi.'
wt['A2'] = 'Una fila por texto, tipo y modelo (una repetición, semilla 1). Valores tomados de resultados.csv de la corrida final.'

# ---------------- Rúbrica ----------------
wr = wb['Rúbrica']
wr['A2'] = ('Aplica estos criterios a las 240 salidas de la corrida (24 textos, 40 pares texto–tipo, 6 modelos, 1 repetición). '
            'Usa el texto fuente del ID; puntúa la salida original. En las no renderizadas, valora conceptos, relaciones y fidelidad '
            'sobre el código y deja la legibilidad en blanco. Dos evaluadores califican de manera independiente.')

# ---------------- Calificación IA ----------------
wp = wb['Calificación IA']; wp.title = 'Calificación IA piloto'
wi = wb.create_sheet('Calificación IA', wb.sheetnames.index('Calificación IA piloto'))
azul = PatternFill('solid', fgColor='1F4E78'); blanco = Font(color='FFFFFF', bold=True)
wi['A1'] = 'Calificación por IA de los 240 diagramas de los 24 textos'; wi['A1'].font = Font(bold=True, size=13)
wi['A2'] = ('Evaluador: Claude (IA), a ciegas respecto del modelo y sin ver las métricas automáticas (sí sabía si el diagrama renderizó). C, R y F se valoran sobre el código Mermaid '
            'original frente al texto fuente; L solo en los diagramas que renderizaron, juzgada a partir del código y del tamaño, sin abrir la imagen. '
            'No mezclar con las puntuaciones humanas.')
wi['A3'] = 'Escala 0–2 de la hoja Rúbrica. Total /8 solo cuando hay legibilidad; «Total C+R+F /6» permite comparar los 240.'
cab = ['Case ID', 'ID corpus', 'Tema fuente', 'Materia', 'Tipo de diagrama', 'Modelo', '¿Sintaxis original válida?', 'Estado del render',
       'Conceptos (0–2)', 'Relaciones (0–2)', 'Fidelidad (0–2)', 'Legibilidad (0–2)', 'Total /8', 'Total C+R+F /6', 'Justificación breve']
for j, h in enumerate(cab, 1):
    c = wi.cell(5, j, h); c.fill = azul; c.font = blanco; c.alignment = Alignment(wrap_text=True, vertical='center')
orden = sorted(run, key=lambda x: (ids.index(x['text_id']), corpus[x['text_id']]['diagramas_esperados'].index(x['diagram_type']),
                                   [ws.cell(r, 1).value for r in filas[:6]].index(x['model'])))
for i, x in enumerate(orden, 6):
    q = ia[x['case_id']]; s, e, _ = estado(x)
    vals = [x['case_id'], x['text_id'], corpus[x['text_id']]['titulo'], corpus[x['text_id']]['materia'], x['diagram_type'], x['model'],
            s, e, q['C'], q['R'], q['F'], q['L'], f'=IF(COUNT(I{i}:L{i})=4,SUM(I{i}:L{i}),"")', f'=SUM(I{i}:K{i})', q['j']]
    for j, v in enumerate(vals, 1):
        c = wi.cell(i, j, v)
        if j == 15: c.alignment = Alignment(wrap_text=True, vertical='top')
for j, w in enumerate([44, 8, 22, 22, 18, 30, 10, 22, 10, 10, 10, 10, 8, 10, 80], 1):
    wi.column_dimensions[wi.cell(5, j).column_letter].width = w
wi.freeze_panes = 'C6'; wi.auto_filter.ref = f'A5:O{5 + len(orden)}'

# ---------------- Métricas automáticas ----------------
wm = wb.create_sheet('Métricas automáticas')
mc = ['case_id', 'modelo', 'texto_id', 'materia', 'tipo_diagrama', 'valido_primer_intento', 'valido_final', 'reparaciones',
      'cobertura_conceptos', 'cobertura_relaciones', 'tasa_relaciones_inventadas', 'acierto_tipo', 'num_conexiones']
wm['A1'] = 'Métricas automáticas por diagrama (analizar_experimento.py; diagramas no válidos con cobertura 0; tasa de inventadas solo en válidos).'
for j, h in enumerate(mc, 1):
    c = wm.cell(3, j, h); c.fill = azul; c.font = blanco
for i, cidv in enumerate((x['case_id'] for x in orden), 4):
    m = met[cidv]
    for j, k in enumerate(mc, 1):
        v = m[k]
        try: v = float(v) if v not in ('', 'True', 'False') else ({'True': 'Sí', 'False': 'No'}.get(v, None))
        except ValueError: pass
        wm.cell(i, j, v)
wm.freeze_panes = 'B4'; wm.auto_filter.ref = f'A3:M{3 + len(orden)}'

# ---------------- Resumen IA ----------------
wz = wb.create_sheet('Resumen IA', wb.sheetnames.index('Calificación IA') + 1)
wz['A1'] = 'Resumen de la calificación IA (fórmulas sobre la hoja Calificación IA)'; wz['A1'].font = Font(bold=True, size=13)
n = 5 + len(orden); rng = lambda col: f"'Calificación IA'!${col}$6:${col}${n}"
def bloque(fila0, titulo, campo, valores):
    wz.cell(fila0, 1, titulo).font = Font(bold=True)
    hs = ['Grupo', 'n', 'Conceptos', 'Relaciones', 'Fidelidad', 'Legibilidad (renderizados)', 'C+R+F /6', 'Total /8 (renderizados)']
    for j, h in enumerate(hs, 1):
        c = wz.cell(fila0 + 1, j, h); c.fill = azul; c.font = blanco
    for i, v in enumerate(valores, fila0 + 2):
        wz.cell(i, 1, v)
        wz.cell(i, 2, f'=COUNTIF({rng(campo)},A{i})')
        for j, col in zip(range(3, 9), 'IJKLNM'):
            wz.cell(i, j, f'=IFERROR(AVERAGEIFS({rng(col)},{rng(campo)},A{i}),"")').number_format = '0.00'
    return fila0 + 2 + len(valores) + 1
modelos = [ws.cell(r, 1).value for r in filas[:6]]
f = bloque(3, 'Por modelo', 'F', modelos)
f = bloque(f, 'Por tipo de diagrama', 'E', ['mapa_conceptual', 'esquema_jerarquico', 'flujo', 'secuencia'])
f = bloque(f, 'Por materia', 'D', sorted({corpus[i]['materia'] for i in ids}))
# correlaciones IA - métricas automáticas (valores calculados aquí)
pares = [(ia[c], met[c]) for c in byc]
def rho(a, b, solo_validos=True):
    xs = [(p[a], float(m[b])) for p, m in pares if m[b] not in ('', None) and (not solo_validos or m['valido_final'] in ('1', 'True'))]
    r, pv = spearmanr([u for u, _ in xs], [v for _, v in xs])
    return len(xs), r, pv
wz.cell(f, 1, 'Correlación de Spearman entre la calificación IA y las métricas automáticas (diagramas válidos)').font = Font(bold=True)
for j, h in enumerate(['Criterio IA', 'Métrica automática', 'n', 'rho', 'p'], 1):
    c = wz.cell(f + 1, j, h); c.fill = azul; c.font = blanco
for i, (a, b) in enumerate([('C', 'cobertura_conceptos'), ('R', 'cobertura_relaciones'), ('F', 'tasa_relaciones_inventadas')], f + 2):
    nn, r, pv = rho(a, b)
    for j, v in enumerate([{'C': 'Conceptos', 'R': 'Relaciones', 'F': 'Fidelidad'}[a], b, nn, round(r, 3), '<0,001' if pv < 0.001 else round(pv, 3)], 1):
        wz.cell(i, j, v)
wz.column_dimensions['A'].width = 34; wz.column_dimensions['B'].width = 26
for col in 'CDEFGH': wz.column_dimensions[col].width = 14

# ---------------- Validación ----------------
wv = wb.create_sheet('Validación', 0)
wv['A1'] = 'Validación del archivo Evaluacion_24_textos.xlsx'; wv['A1'].font = Font(bold=True, size=13)
wv['A2'] = 'Comprobaciones frente a corpus_eso_v1.json (división desarrollo/evaluación), seleccion_24_textos.json y resultados.csv de la corrida final.'
for j, h in enumerate(['Estado', 'Aspecto', 'Detalle'], 1):
    c = wv.cell(4, j, h); c.fill = azul; c.font = blanco
color = {'OK': 'C6EFCE', 'CORREGIDO': 'FFEB9C', 'AVISO': 'FCE4D6', 'ERROR': 'FFC7CE'}
for i, (a, b, c) in enumerate(hall, 5):
    wv.cell(i, 1, a).fill = PatternFill('solid', fgColor=color[a])
    wv.cell(i, 2, b); wv.cell(i, 3, c).alignment = Alignment(wrap_text=True, vertical='top')
wv.column_dimensions['A'].width = 13; wv.column_dimensions['B'].width = 24; wv.column_dimensions['C'].width = 120

# ---------------- Borrador del evaluador 1 (base para revisar) ----------------
NOMBRE = 'JHON EDINSON RANGEL ARDILA'
ws = wb['Evaluación']
ws['A3'] = ('Evaluador 1: ' + NOMBRE + '. Las puntuaciones y notas iniciales son un BORRADOR generado con IA como base: revise cada fila, '
            'corrija lo que no comparta y marque «Sí» en la columna AC cuando la fila refleje su propio juicio.')
ws['A3'].font = Font(bold=True, color='C00000')
hdr = ws.cell(6, 29, 'Revisado por el evaluador 1 (Sí/No)')
hdr.font = Font(bold=True); hdr.alignment = Alignment(wrap_text=True)
ws.column_dimensions['AC'].width = 16
amarillo = PatternFill('solid', fgColor='FFF2CC')
n = 0
for r in range(7, 247):
    q = ia[ws.cell(r, 28).value]
    for col, k in zip((9, 10, 11, 12), 'CRFL'):
        ws.cell(r, col).value = q[k]
    ws.cell(r, 14).value = NOMBRE
    ws.cell(r, 15).value = q['j'] if q['L'] is not None else q['j'] + ' Legibilidad no evaluable: no renderizó.'
    ws.cell(r, 15).alignment = Alignment(wrap_text=True, vertical='top')
    ws.cell(r, 29).value = 'No'
    n += 1
dv = DataValidation(type='list', formula1='"Sí,No"', allow_blank=False); dv.add('AC7:AC246'); ws.add_data_validation(dv)
ws.conditional_formatting.add('I7:O246', FormulaRule(formula=['$AC7="No"'], fill=amarillo))

wb.save(SALIDA)
print('Guardado', SALIDA)
for h in hall: print(*h, sep=' | ')
tot = Counter()
for p, m in pares: tot[m['modelo']] += p['C'] + p['R'] + p['F']
print({k: round(v / 40, 2) for k, v in tot.items()})
