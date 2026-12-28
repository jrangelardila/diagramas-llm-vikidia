import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const base = path.dirname(fileURLToPath(import.meta.url));
const work = path.join(base, 'work');
const input = path.join(base, 'inputs');
const outputRoot = path.join(path.dirname(path.dirname(base)), 'ejecucion final');
const baseUrl = 'http://127.0.0.1:11434';
const modelNames = [
  'qwen3:4b-instruct-2507-q4_K_M',
  'qwen3:8b-q4_K_M',
  'gemma4:e2b-it-q4_K_M',
  'phi4-mini:3.8b-q4_K_M',
  'llama3.1:8b-instruct-q4_K_M',
  'mistral:7b-instruct-v0.3-q4_K_M',
];
const selectedIds = ['T20', 'T33', 'T43', 'T99'];
const maxRepairs = 6;
const maxJsonRetries = 2;
const delayMs = 2000;
const timestamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
let runDir = path.join(outputRoot, `run_cuatro_${timestamp}`);
const dirs = Object.fromEntries(['estructura_original', 'respuestas_mermaid', 'mermaid_original', 'mermaid_reparado', 'renderizados', 'respuestas_reparacion', 'errores'].map(n => [n, path.join(runDir, n)]));

const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const slug = s => s.replace(/[^A-Za-z0-9._-]+/g, '_').replace(/^[_\.]+|[_\.]+$/g, '') || 'model';
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
for (const d of Object.values(dirs)) fs.mkdirSync(d, { recursive: true });
fs.copyFileSync(path.join(base, 'puppeteer_config.json'), path.join(runDir, 'puppeteer_config.json'));

async function getJson(url, options) {
  const response = await fetch(url, options);
  const body = await response.text();
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}: ${body.slice(0, 1500)}`);
  return JSON.parse(body);
}
async function generate(model, prompt, seed = 1, temperature = 0.2) {
  const result = await getJson(`${baseUrl}/api/generate`, {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ model, prompt, stream: false, think: false,
      options: { temperature, top_p: 0.9, seed, num_ctx: 8192, num_predict: 4096 } }),
    signal: AbortSignal.timeout(30 * 60 * 1000),
  });
  return result;
}
function parseJsonResponse(text) {
  const fence = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const candidate = fence ? fence[1] : text;
  for (let start = 0; start < candidate.length; start++) {
    if (candidate[start] !== '{' && candidate[start] !== '[') continue;
    const stack = [];
    let inString = false, escaped = false;
    for (let i = start; i < candidate.length; i++) {
      const ch = candidate[i];
      if (inString) {
        if (escaped) escaped = false;
        else if (ch === '\\') escaped = true;
        else if (ch === '"') inString = false;
        continue;
      }
      if (ch === '"') { inString = true; continue; }
      if (ch === '{' || ch === '[') stack.push(ch);
      else if (ch === '}' || ch === ']') {
        const open = stack.pop();
        if ((open === '{' && ch !== '}') || (open === '[' && ch !== ']')) break;
        if (!stack.length) {
          try {
            const value = JSON.parse(candidate.slice(start, i + 1));
            if (value && Array.isArray(value.conceptos) && Array.isArray(value.relaciones)) return { value, error: '' };
          } catch {}
          break;
        }
      }
    }
  }
  return { value: null, error: 'No se encontró un objeto JSON completo con arrays conceptos y relaciones.' };
}
function extractMermaid(text) {
  const blocks = [...text.matchAll(/```(?:mermaid)?\s*\r?\n([\s\S]*?)```/gi)].map(m => m[1].trim()).filter(Boolean);
  if (blocks.length) return blocks.join('\n\n') + '\n';
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const headers = new Set(['flowchart', 'graph', 'sequencediagram', 'classdiagram', 'statediagram', 'erdiagram', 'journey', 'gantt', 'pie', 'mindmap', 'timeline', 'gitgraph', 'quadrantchart', 'xychart-beta', 'sankey-beta', 'block-beta']);
  const i = lines.findIndex(line => headers.has(line.trim().split(/\s+/, 1)[0].toLowerCase().replace(/;$/, '')));
  return i < 0 ? null : lines.slice(i).join('\n').trim() + '\n';
}
function ensureDiagramHeader(code, type) {
  const trimmed = code.trimStart();
  if (type === 'mapa_conceptual' && !/^(?:flowchart|graph)\b/i.test(trimmed)) return `flowchart TD\n${trimmed}`;
  if (type === 'esquema_jerarquico' && !/^mindmap\b/i.test(trimmed)) return `mindmap\n${trimmed}`;
  return code;
}
function normalizeMindmapRoots(code, type) {
  if (type !== 'esquema_jerarquico') return code;
  const lines = code.replace(/\r\n/g, '\n').split('\n');
  const header = lines.findIndex(line => /^\s*mindmap\s*$/i.test(line));
  if (header < 0) return code;
  const content = lines.slice(header + 1);
  const indices = content.map((line, index) => line.trim() ? index : -1).filter(index => index >= 0);
  if (indices.length < 2) return code;
  const rootIndex = indices[0];
  const root = content[rootIndex].trimStart();
  const childIndices = indices.slice(1);
  const minIndent = Math.min(...childIndices.map(index => (content[index].match(/^\s*/) || [''])[0].length));
  const normalized = [root];
  let cursor = rootIndex + 1;
  while (cursor < content.length) {
    const line = content[cursor];
    if (!line.trim()) normalized.push('');
    else {
      const indent = (line.match(/^\s*/) || [''])[0].length;
      normalized.push(`  ${' '.repeat(Math.max(0, indent - minIndent))}${line.trimStart()}`);
    }
    cursor++;
  }
  return `${lines.slice(0, header + 1).join('\n')}\n${normalized.join('\n')}`;
}
function render(source, destination) {
  const puppeteer = path.join(runDir, 'puppeteer_config.json');
  try {
    const quote = value => `'${value.replaceAll("'", "''")}'`;
    const command = `& 'mmdc.cmd' -i ${quote(source)} -o ${quote(destination)} -p ${quote(puppeteer)}`;
    const stdout = execFileSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', command], { encoding: 'utf8', timeout: 300000, windowsHide: true, maxBuffer: 10 * 1024 * 1024 });
    return { ok: fs.existsSync(destination), log: stdout.trim() };
  } catch (error) {
    return { ok: false, log: `${error.stdout || ''}\n${error.stderr || ''}\n${error.message}`.trim() };
  }
}
function csvCell(v) {
  if (v === null || v === undefined) return '""';
  return `"${String(v).replaceAll('"', '""')}"`;
}
function writeCsv(rows) {
  const fields = ['case_id','text_id','title','diagram_type','model','model_digest','repeat','seed','generation_ok','intermediate_json_ok','intermediate_error','json_retries_used','initial_render_ok','final_render_ok','repair_attempts_used','structure_raw','structure_json','diagram_raw','mermaid_original','mermaid_final','render_png','api_calls','api_seconds','load_seconds','prompt_tokens','output_tokens','repair_seconds','case_wall_seconds','ollama_model_size_mb','ollama_model_vram_mb','gpu_total_memory_used_mb','temperature','top_p','num_ctx','num_predict','extract_prompt_sha256','diagram_prompt_sha256','error_log'];
  const lines = [fields.map(csvCell).join(','), ...rows.map(row => fields.map(f => csvCell(row[f])).join(','))];
  fs.writeFileSync(path.join(runDir, 'resultados.csv'), '\ufeff' + lines.join('\r\n') + '\r\n', 'utf8');
}
function version(command) {
  return execFileSync('cmd.exe', ['/d', '/s', '/c', command], { encoding: 'utf8', timeout: 30000, windowsHide: true }).trim();
}
function nvidiaSnapshot() {
  try {
    return execFileSync('nvidia-smi', ['--query-gpu=memory.used,power.draw', '--format=csv,noheader,nounits'], { encoding: 'utf8', timeout: 5000, windowsHide: true }).trim();
  } catch { return ''; }
}

const corpusPath = path.join(input, 'corpus_eso_v1_corregido.json');
const schemaPath = path.join(input, 'corpus.schema.json');
const corpusRaw = fs.readFileSync(corpusPath);
const corpus = JSON.parse(corpusRaw.toString('utf8').replace(/^\uFEFF/, ''));
const schemaRaw = fs.readFileSync(schemaPath);
const schema = JSON.parse(schemaRaw.toString('utf8').replace(/^\uFEFF/, ''));
const records = new Map(corpus.textos.map(r => [r.id.toUpperCase(), r]));
const selected = selectedIds.map(id => {
  const row = records.get(id);
  if (!row) throw new Error(`No se encontró ${id} en el corpus corregido.`);
  if (row.conjunto !== 'evaluacion') throw new Error(`${id} no pertenece al conjunto evaluacion.`);
  return row;
});
const expectedPairs = selected.flatMap(record => record.diagramas_esperados.map(type => ({ record, type })));
const expectedCases = expectedPairs.length * modelNames.length;
const prompts = Object.fromEntries(['extraer_estructura','mapa_conceptual','esquema_jerarquico'].map(name => [name, fs.readFileSync(path.join(work, 'prompts', `${name}.txt`), 'utf8').replace(/^\uFEFF/, '')]));
const tags = await getJson(`${baseUrl}/api/tags`);
const tagMap = new Map(tags.models.map(m => [m.name, m]));
for (const name of modelNames) if (!tagMap.has(name)) throw new Error(`Modelo no instalado: ${name}`);
const ollamaVersion = await getJson(`${baseUrl}/api/version`);
const details = {};
for (const name of modelNames) details[name] = await getJson(`${baseUrl}/api/show`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ model: name }) });

const renderVersion = version('mmdc --version');
const hardware = { ram_total_gb: 31.71, gpu: 'NVIDIA GeForce RTX 4060 Laptop GPU', gpu_memory_total_mib: 8188, driver_version: '621.47', note: 'Datos de hardware informados en la comprobación previa; la memoria GPU dinámica se observa durante los casos.' };
const config = {
  run_started: new Date().toISOString(), corpus: corpusPath, corpus_sha256: sha(corpusRaw), schema: schemaPath, schema_sha256: sha(schemaRaw),
  selected_text_ids: selectedIds, selected_text_titles: Object.fromEntries(selected.map(r => [r.id, r.titulo])),
  text_diagram_pairs: expectedPairs.map(({record,type}) => ({text_id:record.id,title:record.titulo,diagram_type:type})), expected_cases: expectedCases,
  models: modelNames, model_digests: Object.fromEntries(modelNames.map(n => [n, tagMap.get(n).digest])), model_details: details,
  ollama_version: ollamaVersion.version, mermaid_cli_version: renderVersion, temperature: 0.2, top_p: 0.9, seed: 1, repetitions: 1,
  num_ctx: 8192, num_predict: 4096, think: false, max_mermaid_repairs: maxRepairs, max_json_retries: maxJsonRetries, strict_json_gate: true,
  generator: path.join(base, 'run_four_texts.mjs'), generator_sha256: sha(fs.readFileSync(path.join(base, 'run_four_texts.mjs'))),
  prompts_sha256: Object.fromEntries(Object.entries(prompts).map(([k,v]) => [`${k}.txt`,sha(v)])), hardware,
  note: 'Solo se genera la segunda etapa si se obtiene JSON completo con conceptos y relaciones. Gemma4 puede subestimar memoria en ollama ps; no interpretar size como VRAM real.'
};
fs.writeFileSync(path.join(runDir, 'configuracion.json'), JSON.stringify(config, null, 2), 'utf8');
fs.writeFileSync(path.join(runDir, 'schema_corpus.json'), schemaRaw);
fs.writeFileSync(path.join(runDir, 'corpus_sha256.txt'), `${sha(corpusRaw)}  corpus_eso_v1_corregido.json\n${sha(schemaRaw)}  corpus.schema.json\n`);

const rows = [];
let caseNo = 0;
for (const { record, type } of expectedPairs) {
  const extractPrompt = prompts.extraer_estructura.replaceAll('{titulo}', record.titulo).replaceAll('{texto}', record.texto);
  const diagramTemplate = prompts[type];
  if (!diagramTemplate) throw new Error(`Falta el prompt para ${type}`);
  for (const model of modelNames) {
    caseNo++;
    const stem = `${record.id}_${type}_${slug(model)}_rep1`;
    const startTime = Date.now();
    const row = { case_id:stem,text_id:record.id,title:record.titulo,diagram_type:type,model,model_digest:tagMap.get(model).digest,repeat:1,seed:1,
      generation_ok:false,intermediate_json_ok:false,intermediate_error:'',json_retries_used:0,initial_render_ok:false,final_render_ok:false,repair_attempts_used:0,
      api_calls:0,api_seconds:0,load_seconds:0,prompt_tokens:0,output_tokens:0,repair_seconds:0,temperature:.2,top_p:.9,num_ctx:8192,num_predict:4096,
      extract_prompt_sha256:sha(extractPrompt),diagram_prompt_sha256:'',error_log:'' };
    console.log(`[${caseNo}/${expectedCases}] ${stem}`);
    try {
      const systemBefore = nvidiaSnapshot();
      const rawPath = path.join(dirs.estructura_original, `${stem}.txt`);
      const first = await generate(model, extractPrompt, 1);
      row.api_calls++; row.api_seconds += (first.total_duration || 0) / 1e9; row.load_seconds += (first.load_duration || 0) / 1e9;
      row.prompt_tokens += first.prompt_eval_count || 0; row.output_tokens += first.eval_count || 0;
      let firstText = String(first.response || '');
      fs.writeFileSync(rawPath, firstText, 'utf8'); row.structure_raw = rawPath;
      let parsed = parseJsonResponse(firstText);
      for (let retry = 1; !parsed.value && retry <= maxJsonRetries; retry++) {
        const retryPrompt = `${extractPrompt}\n\nREINTENTO DE FORMATO: tu respuesta anterior no produjo JSON válido (${parsed.error}). Vuelve a extraer desde el texto fuente y devuelve un objeto JSON completo y parseable. No copies una salida truncada. Respeta el máximo de 16 conceptos y 20 relaciones y usa evidencias breves. Devuelve únicamente el objeto JSON.`;
        const retryResponse = await generate(model, retryPrompt, 100 + retry, 0.55);
        row.api_calls++; row.api_seconds += (retryResponse.total_duration || 0) / 1e9; row.load_seconds += (retryResponse.load_duration || 0) / 1e9;
        row.prompt_tokens += retryResponse.prompt_eval_count || 0; row.output_tokens += retryResponse.eval_count || 0;
        firstText = String(retryResponse.response || '');
        fs.writeFileSync(path.join(dirs.estructura_original, `${stem}_json_reintento${retry}.txt`), firstText, 'utf8');
        row.json_retries_used = retry;
        parsed = parseJsonResponse(firstText);
      }
      row.intermediate_json_ok = !!parsed.value; row.intermediate_error = parsed.error;
      if (!parsed.value) throw new Error(`Etapa JSON inválida; se omitió Mermaid: ${parsed.error}`);
      const jsonPath = path.join(dirs.estructura_original, `${stem}.json`);
      fs.writeFileSync(jsonPath, JSON.stringify(parsed.value, null, 2), 'utf8'); row.structure_json = jsonPath;

      const diagramPrompt = diagramTemplate.replaceAll('{titulo}', record.titulo).replaceAll('{texto}', record.texto).replaceAll('{estructura}', JSON.stringify(parsed.value, null, 2));
      row.diagram_prompt_sha256 = sha(diagramPrompt);
      const second = await generate(model, diagramPrompt, 1);
      row.api_calls++; row.api_seconds += (second.total_duration || 0) / 1e9; row.load_seconds += (second.load_duration || 0) / 1e9;
      row.prompt_tokens += second.prompt_eval_count || 0; row.output_tokens += second.eval_count || 0;
      const secondText = String(second.response || '');
      const responsePath = path.join(dirs.respuestas_mermaid, `${stem}.txt`);
      fs.writeFileSync(responsePath, secondText, 'utf8'); row.diagram_raw = responsePath;
      let code = extractMermaid(secondText) || (secondText.trim() ? `${secondText.trim()}\n` : null);
      if (!code) throw new Error('La segunda etapa devolvió una respuesta vacía, sin código que se pueda validar.');
      code = normalizeMindmapRoots(ensureDiagramHeader(code, type), type);
      row.generation_ok = true;
      let mermaidPath = path.join(dirs.mermaid_original, `${stem}.mmd`);
      fs.writeFileSync(mermaidPath, code, 'utf8'); row.mermaid_original = mermaidPath;
      for (let attempt = 0; attempt <= maxRepairs; attempt++) {
        const imagePath = path.join(dirs.renderizados, `${stem}${attempt ? `_reparado${attempt}` : ''}.png`);
        const rendered = render(mermaidPath, imagePath);
        if (attempt === 0) row.initial_render_ok = rendered.ok;
        if (rendered.ok) { row.final_render_ok = true; row.render_png = imagePath; row.mermaid_final = mermaidPath; break; }
        if (attempt === maxRepairs || !/parse error|lexical error|parser\.parseerror|expecting ['"]|syntax error|unknown diagram|no diagram type detected|there can be only one root|no parent could be found/i.test(rendered.log)) {
          const logPath = path.join(dirs.errores, `${stem}.txt`); fs.writeFileSync(logPath, rendered.log, 'utf8'); row.error_log = logPath; break;
        }
        const repairPrompt = 'Corrige únicamente los errores indicados por Mermaid CLI. Conserva conceptos, relaciones y sentido. No cambies el tipo de diagrama ni agregues contenido. Asegura que la primera línea sea flowchart TD para mapa conceptual y mindmap para esquema jerárquico. En flowchart usa IDs ASCII simples, nodos A["Etiqueta"] y una relación por línea A -->|etiqueta breve| B; elimina texto suelto, dos puntos usados como enlaces y flechas mal formadas. En mindmap conserva exactamente un nodo raíz y coloca todas las ramas indentadas debajo de ella. Devuelve solo código Mermaid, sin Markdown ni explicación.\n\n' + `Error exacto del validador:\n${rendered.log.slice(0,5000)}\n\nCódigo que debes corregir:\n${code}`;
        const repairStart = Date.now();
        const repaired = await generate(model, repairPrompt, 200 + row.repair_attempts_used, 0.35);
        row.repair_seconds += (Date.now() - repairStart) / 1000; row.api_calls++; row.api_seconds += (repaired.total_duration || 0) / 1e9; row.load_seconds += (repaired.load_duration || 0) / 1e9;
        row.prompt_tokens += repaired.prompt_eval_count || 0; row.output_tokens += repaired.eval_count || 0; row.repair_attempts_used++;
        const repairText = String(repaired.response || '');
        fs.writeFileSync(path.join(dirs.respuestas_reparacion, `${stem}_intento${row.repair_attempts_used}.txt`), repairText, 'utf8');
        code = normalizeMindmapRoots(ensureDiagramHeader(extractMermaid(repairText) || repairText.trim() + '\n', type), type);
        mermaidPath = path.join(dirs.mermaid_reparado, `${stem}_intento${row.repair_attempts_used}.mmd`);
        fs.writeFileSync(mermaidPath, code, 'utf8');
      }
      const ps = await getJson(`${baseUrl}/api/ps`).catch(() => ({models:[]}));
      const loaded = (ps.models || []).find(m => m.name === model || m.model === model);
      if (loaded) { row.ollama_model_size_mb = Math.round(loaded.size / 1048576); row.ollama_model_vram_mb = Math.round((loaded.size_vram || 0) / 1048576); }
      const gpuText = nvidiaSnapshot(); row.gpu_total_memory_used_mb = gpuText;
      row.gpu_before = systemBefore;
    } catch (error) {
      const message = `${error?.stack || error}`;
      const errorPath = path.join(dirs.errores, `${stem}_ejecucion.txt`);
      fs.writeFileSync(errorPath, message, 'utf8'); row.error_log = errorPath;
    }
    row.case_wall_seconds = (Date.now() - startTime) / 1000;
    rows.push(row); writeCsv(rows);
    console.log(`  JSON=${row.intermediate_json_ok} Mermaid=${row.generation_ok} render=${row.final_render_ok} repairs=${row.repair_attempts_used} calls=${row.api_calls}`);
    await sleep(delayMs);
  }
}

config.run_finished = new Date().toISOString();
fs.writeFileSync(path.join(runDir, 'configuracion.json'), JSON.stringify(config, null, 2), 'utf8');
const jsonFailures = rows.filter(r => !r.intermediate_json_ok);
const finalValid = rows.filter(r => r.final_render_ok).length;
const summary = [
  '# Corrida focalizada: cuatro textos', '',
  `- Casos previstos/registrados: ${expectedCases}/${rows.length}.`,
  `- JSON válido: ${rows.filter(r => r.intermediate_json_ok).length}/${rows.length}.`,
  `- Mermaid renderizado al primer intento: ${rows.filter(r => r.initial_render_ok).length}/${rows.length}.`,
  `- Mermaid renderizado tras reparación: ${finalValid}/${rows.length}.`,
  `- Reintentos de extracción JSON usados: ${rows.reduce((s,r)=>s+(r.json_retries_used||0),0)}.`,
  `- Llamadas a Ollama: ${rows.reduce((s,r)=>s+(r.api_calls||0),0)}.`,
  `- Segundos de inferencia: ${rows.reduce((s,r)=>s+(r.api_seconds||0),0).toFixed(1)}.`,
  `- Tokens de salida: ${rows.reduce((s,r)=>s+(r.output_tokens||0),0)}.`,
  `- Casos detenidos por JSON inválido: ${jsonFailures.length}.`, '',
  'Los casos con JSON inválido no se enviaron a la generación Mermaid. La validez sintáctica no acredita fidelidad semántica.',
].join('\n') + '\n';
fs.writeFileSync(path.join(runDir, 'resumen_corrida.md'), summary, 'utf8');
console.log(`\nTerminada. Resultados: ${runDir}`);
