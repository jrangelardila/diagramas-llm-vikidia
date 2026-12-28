#!/usr/bin/env python3
"""Generación final TFM: pares texto-tipo del conjunto de evaluación, tres semillas."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, os, platform, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
from typing import Any
from importlib import metadata
import automatizacion_utils as util

DEFAULT_MODELS = ["qwen3:4b-instruct-2507-q4_K_M", "qwen3:8b-q4_K_M", "gemma4:e2b-it-q4_K_M", "phi4-mini:3.8b-q4_K_M", "llama3.1:8b-instruct-q4_K_M", "mistral:7b-instruct-v0.3-q4_K_M"]
DIAGRAMS = {"flujo", "secuencia", "mapa_conceptual", "esquema_jerarquico"}
REPS = (1, 2, 3)
BASE = Path(__file__).resolve().parent

def generate(base: str, model: str, prompt: str, seed: int) -> dict[str, Any]:
    payload = {"model": model, "prompt": prompt, "stream": False, "think": False,
               "options": {"temperature": .2, "top_p": .9, "seed": seed, "num_ctx": 8192, "num_predict": 2048}}
    req = urllib.request.Request(base.rstrip("/") + "/api/generate", data=json.dumps(payload, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=1800) as r: return json.loads(r.read().decode())

def tags(base: str) -> dict[str, str]:
    req=urllib.request.Request(base.rstrip("/")+"/api/tags")
    with urllib.request.urlopen(req,timeout=20) as r: data=json.loads(r.read().decode())
    return {m.get("name",""):m.get("digest","") for m in data.get("models",[])}

def model_details(base: str, names: list[str]) -> dict[str, Any]:
    out={}
    for name in names:
        req=urllib.request.Request(base.rstrip("/")+"/api/show",data=json.dumps({"model":name}).encode(),headers={"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(req,timeout=30) as r: data=json.loads(r.read().decode())
        out[name]=data.get("details",{})
    return out

def mmdc_version(path: str) -> str:
    if path.lower().endswith(".ps1"):
        shell=shutil.which("powershell") or shutil.which("pwsh") or "powershell.exe"
        cmd=[shell,"-NoProfile","-ExecutionPolicy","Bypass","-File",path,"--version"]
    else: cmd=[path,"--version"]
    try:
        p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30)
        return (p.stdout+p.stderr).strip() or "no disponible"
    except Exception as e: return f"no disponible: {type(e).__name__}: {e}"

def hardware_info() -> dict[str, Any]:
    info={"os":platform.platform(),"processor":platform.processor(),"logical_cpus":os.cpu_count()}
    try:
        import psutil
        info["ram_total_mb"]=round(psutil.virtual_memory().total/1024/1024)
        info["psutil_version"]=metadata.version("psutil")
    except Exception: info["ram_total_mb"]=""
    nvsmi=shutil.which("nvidia-smi")
    if nvsmi:
        try:
            p=subprocess.run([nvsmi,"--query-gpu=name,memory.total","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=10,check=True)
            info["gpu"]=[x.strip() for x in p.stdout.splitlines()]
        except Exception: info["gpu"]="disponible, sin metadatos"
    else: info["gpu"]="nvidia-smi no disponible"
    return info

def ollama_version(base: str) -> str:
    req=urllib.request.Request(base.rstrip("/")+"/api/version")
    with urllib.request.urlopen(req,timeout=20) as r: return json.loads(r.read().decode()).get("version", "desconocida")

def parse_json(s: str) -> tuple[Any,str]:
    m=re.search(r"```(?:json)?\s*(.*?)```",s,re.I|re.S); s=m.group(1).strip() if m else s.strip()
    try: return json.loads(s),""
    except json.JSONDecodeError as e: return None,str(e)

def csv_write(path: Path, fields: list[str], rows: list[dict[str,Any]]) -> None:
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def main() -> int:
    p=argparse.ArgumentParser(description="Corrida final reproducible del TFM")
    p.add_argument("--corpus",default=str(BASE.parent/"inputs"/"corpus_eso_v2.json")); p.add_argument("--output",default="resultados")
    p.add_argument("--models",nargs="+",default=DEFAULT_MODELS); p.add_argument("--base-url",default=os.environ.get("OLLAMA_HOST","http://127.0.0.1:11434"))
    p.add_argument("--delay",type=float,default=2); p.add_argument("--max-repair-attempts",type=int,default=2); p.add_argument("--resume")
    a=p.parse_args(); cp=Path(a.corpus).resolve(); data=json.loads(cp.read_text(encoding="utf-8-sig")); evals=[x for x in data["textos"] if x.get("conjunto")=="evaluacion"]
    if a.max_repair_attempts < 0: raise ValueError("--max-repair-attempts no puede ser negativo")
    pairs=[(r,t,m,rep) for r in evals for t in r.get("diagramas_esperados",[]) for m in a.models for rep in REPS]
    combos=sum(len(r.get("diagramas_esperados",[])) for r in evals)
    if len(a.models)==6 and (len(evals),combos,len(pairs))!=(120,196,3528): raise ValueError(f"Diseño distinto del protocolo: textos={len(evals)}, pares={combos}, casos={len(pairs)}")
    promptdir=BASE/"prompts"; extract_template=(promptdir/"extraer_estructura.txt").read_text(encoding="utf-8-sig")
    diagram_templates={t:(promptdir/f"{t}.txt").read_text(encoding="utf-8-sig") for t in DIAGRAMS}
    model_tags=tags(a.base_url); missing=[m for m in a.models if m not in model_tags]
    if missing: raise ValueError("Modelos no instalados (comprueba `ollama list`): "+", ".join(missing))
    run=Path(a.resume).resolve() if a.resume else Path(a.output).resolve()/dt.datetime.now().strftime("run_final_%Y%m%d_%H%M%S")
    names=["estructura_original","respuestas_mermaid","mermaid_original","mermaid_reparado","renderizados","respuestas_reparacion","errores"]
    d={n:run/n for n in names}
    for x in d.values(): x.mkdir(parents=True,exist_ok=True)
    cp_csv=run/"resultados.csv"; old=[]
    if cp_csv.exists():
        with cp_csv.open("r",newline="",encoding="utf-8-sig") as f: old=list(csv.DictReader(f))
    fields=["case_id","text_id","title","diagram_type","model","model_digest","repeat","seed","generation_ok","intermediate_json_ok","intermediate_error","initial_render_ok","final_render_ok","repair_attempts_used","structure_json","structure_raw","diagram_raw","mermaid_original","mermaid_final","render_png","api_calls","api_seconds","load_seconds","prompt_tokens","output_tokens","repair_seconds","case_wall_seconds","ollama_peak_rss_mb","ollama_peak_cpu_percent","system_peak_cpu_percent","system_peak_ram_used_mb","system_peak_ram_percent","ollama_model_size_mb","ollama_model_vram_mb","gpu_peak_memory_mb_max_device","gpu_peak_power_w","gpu_energy_estimated_wh","temperature","top_p","num_ctx","num_predict","extract_prompt_sha256","diagram_prompt_sha256","error_log"]
    rows=old; done={r.get("case_id") for r in rows}; run.mkdir(parents=True,exist_ok=True)
    cfg=run/"configuracion.json"
    schema_path=cp.parent/"corpus.schema.json"; mmdc_path=util.find_mmdc(); hw=hardware_info()
    current_config={"corpus":str(cp),"corpus_sha256":hashlib.sha256(cp.read_bytes()).hexdigest(),"schema":str(schema_path),"schema_sha256":hashlib.sha256(schema_path.read_bytes()).hexdigest() if schema_path.exists() else "no encontrado","texts":len(evals),"text_diagram_pairs":combos,"expected_cases":len(pairs),"models":a.models,"model_digests":{m:model_tags[m] for m in a.models},"model_details":model_details(a.base_url,a.models),"ollama_version":ollama_version(a.base_url),"temperature":.2,"top_p":.9,"seeds":list(REPS),"num_ctx":8192,"num_predict":2048,"think":False,"max_repairs":a.max_repair_attempts,"python":sys.version,"python_packages":{"psutil":hw.get("psutil_version","no instalado"),"jsonschema":metadata.version("jsonschema") if any(d.metadata.get("Name")=="jsonschema" for d in metadata.distributions()) else "no instalado","openpyxl":metadata.version("openpyxl") if any(d.metadata.get("Name")=="openpyxl" for d in metadata.distributions()) else "no instalado"},"mmdc_path":mmdc_path,"mmdc_version":mmdc_version(mmdc_path),"hardware":hw,"generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"utilities_sha256":hashlib.sha256(Path(util.__file__).read_bytes()).hexdigest(),"prompts_sha256":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in promptdir.glob("*.txt")}}
    if cfg.exists():
        prior=json.loads(cfg.read_text(encoding="utf-8"))
        for key in ("corpus_sha256","schema_sha256","models","model_digests","temperature","top_p","seeds","num_ctx","num_predict","think","max_repairs","ollama_version","mmdc_version","python","hardware","generator_sha256","utilities_sha256","prompts_sha256"):
            if prior.get(key)!=current_config.get(key): raise ValueError(f"No se puede reanudar: cambió {key} respecto de configuracion.json")
    else: cfg.write_text(json.dumps(current_config,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"{len(evals)} textos / {combos} pares texto-tipo / {len(pairs)} generaciones previstas; {len(done)} ya registradas.",flush=True)
    for i,(rec,typ,model,rep) in enumerate(pairs,1):
        case=f"{rec['id']}_{typ}_{util.slug(model)}_rep{rep}"
        if case in done: continue
        stem=case; text=str(rec["texto"])
        ep=extract_template.replace("{titulo}",str(rec.get("titulo",""))).replace("{texto}",text)
        dp=diagram_templates[typ].replace("{titulo}",str(rec.get("titulo",""))).replace("{texto}",text)
        v={k:"" for k in fields}; v.update(case_id=case,text_id=rec["id"],title=rec.get("titulo",""),diagram_type=typ,model=model,model_digest=model_tags[model],repeat=rep,seed=rep,generation_ok=False,intermediate_json_ok=False,intermediate_error="",initial_render_ok=False,final_render_ok=False,repair_attempts_used=0,api_calls=0,api_seconds=0.,load_seconds=0.,prompt_tokens=0,output_tokens=0,repair_seconds=0.,case_wall_seconds=0.,temperature=.2,top_p=.9,num_ctx=8192,num_predict=2048,extract_prompt_sha256=hashlib.sha256(ep.encode()).hexdigest(),diagram_prompt_sha256="")
        start=time.perf_counter(); sampler=util.ResourceSampler(a.base_url,model); sampler.start(); err=""
        print(f"[{i}/{len(pairs)}] {case}",flush=True)
        try:
            one=generate(a.base_url,model,ep,rep); one_text=str(one.get("response","")); raw1=d["estructura_original"]/f"{stem}.txt"; raw1.write_text(one_text,encoding="utf-8"); v["structure_raw"]=str(raw1)
            obj,jerr=parse_json(one_text); v["intermediate_json_ok"]=obj is not None; v["intermediate_error"]=jerr
            if obj is not None:
                objpath=d["estructura_original"]/f"{stem}.json"; objpath.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8"); v["structure_json"]=str(objpath); structured=json.dumps(obj,ensure_ascii=False,indent=2)
            else: structured=one_text
            full=dp.replace("{estructura}",structured); v["diagram_prompt_sha256"]=hashlib.sha256(full.encode()).hexdigest()
            two=generate(a.base_url,model,full,rep); raw2=d["respuestas_mermaid"]/f"{stem}.txt"; raw2.write_text(str(two.get("response","")),encoding="utf-8"); v["diagram_raw"]=str(raw2)
            v["api_calls"]=2; v["api_seconds"]=(one.get("total_duration",0)+two.get("total_duration",0))/1e9; v["load_seconds"]=(one.get("load_duration",0)+two.get("load_duration",0))/1e9; v["prompt_tokens"]=one.get("prompt_eval_count",0)+two.get("prompt_eval_count",0); v["output_tokens"]=one.get("eval_count",0)+two.get("eval_count",0)
            code=util.extract_mermaid(str(two.get("response","")))
            if not code: raise ValueError("No se extrajo código Mermaid del segundo paso")
            original=d["mermaid_original"]/f"{stem}.mmd"; original.write_text(code,encoding="utf-8"); v["mermaid_original"]=str(original); v["generation_ok"]=True
            current=code; mmdc=util.find_mmdc(); final_path=original
            for attempt in range(a.max_repair_attempts+1):
                img=d["renderizados"]/f"{stem}{'_reparado'+str(attempt) if attempt else ''}.png"
                ok,msg,_=util.render(mmdc,final_path,img); v["initial_render_ok"]=ok if attempt==0 else v["initial_render_ok"]
                if ok: v["final_render_ok"]=True; v["render_png"]=str(img); v["mermaid_final"]=str(final_path); break
                if not util.is_mermaid_syntax_error(msg) or attempt==a.max_repair_attempts: err=msg; break
                rp=util.repair_prompt(current,msg); t=time.perf_counter(); rr=generate(a.base_url,model,rp,rep); v["repair_seconds"]+=time.perf_counter()-t; v["api_calls"]+=1; v["api_seconds"]+=rr.get("total_duration",0)/1e9; v["load_seconds"]+=rr.get("load_duration",0)/1e9; v["prompt_tokens"]+=rr.get("prompt_eval_count",0); v["output_tokens"]+=rr.get("eval_count",0); v["repair_attempts_used"]=attempt+1
                (d["respuestas_reparacion"]/f"{stem}_intento{attempt+1}.txt").write_text(str(rr.get("response","")),encoding="utf-8"); current=util.extract_mermaid(str(rr.get("response",""))) or str(rr.get("response","" )).strip(); final_path=d["mermaid_reparado"]/f"{stem}_intento{attempt+1}.mmd"; final_path.write_text(current.rstrip()+"\n",encoding="utf-8")
            if err: log=d["errores"]/f"{stem}.txt"; log.write_text(err,encoding="utf-8"); v["error_log"]=str(log)
        except Exception as e:
            log=d["errores"]/f"{stem}_ejecucion.txt"; log.write_text(f"{type(e).__name__}: {e}",encoding="utf-8"); v["error_log"]=str(log)
        finally:
            v.update(sampler.stop()); v["case_wall_seconds"]=round(time.perf_counter()-start,3); rows.append(v); done.add(case); csv_write(cp_csv,fields,rows)
            print(f"  generado={v['generation_ok']} válido_primero={v['initial_render_ok']} válido_final={v['final_render_ok']} reparaciones={v['repair_attempts_used']}",flush=True)
        time.sleep(max(0,a.delay))
    summary=["# Corrida final TFM","",f"- Casos registrados: {len(rows)}/{len(pairs)}.",f"- Mermaid válidos al primer intento: {sum(str(x.get('initial_render_ok')).lower()=='true' for x in rows)}.",f"- Válidos tras reparación: {sum(str(x.get('final_render_ok')).lower()=='true' for x in rows)}.",f"- Llamadas Ollama: {sum(int(x.get('api_calls') or 0) for x in rows)}.",f"- Tiempo de inferencia (s): {sum(float(x.get('api_seconds') or 0) for x in rows):.1f}.",f"- Tokens de salida: {sum(int(x.get('output_tokens') or 0) for x in rows)}.",f"- Energía GPU estimada (Wh): {sum(float(x.get('gpu_energy_estimated_wh') or 0) for x in rows):.4f}.","","Los resultados sintácticos no equivalen a fidelidad semántica; se evalúan sobre las salidas conservadas."]
    (run/"resumen_corrida.md").write_text("\n".join(summary)+"\n",encoding="utf-8")
    appendix=["# Datos para el apéndice de reproducibilidad","",f"- Corpus versión 2.0, SHA-256: `{current_config['corpus_sha256']}`.",f"- Esquema JSON, SHA-256: `{current_config['schema_sha256']}`.",f"- Diseño: {len(evals)} textos de evaluación, {combos} combinaciones texto-tipo, {len(a.models)} modelos, tres repeticiones (semillas 1, 2 y 3); {len(pairs)} generaciones iniciales previstas.",f"- Modelos/digest: `{json.dumps(current_config['model_digests'],ensure_ascii=False)}`.",f"- Ollama: `{current_config['ollama_version']}`; Mermaid CLI: `{current_config['mmdc_version']}`.",f"- Python: `{current_config['python'].splitlines()[0]}`; paquetes: `{json.dumps(current_config['python_packages'],ensure_ascii=False)}`.","- Parámetros: temperatura 0,2; top-p 0,9; contexto 8192; máximo 2048 tokens por llamada; `think=false`; hasta dos reparaciones Mermaid.",f"- Hardware: `{json.dumps(current_config['hardware'],ensure_ascii=False)}`.","- Prompts (SHA-256):"]
    appendix += [f"  - `{name}`: `{digest}`." for name,digest in current_config["prompts_sha256"].items()]
    appendix += [f"- Generador SHA-256: `{current_config['generator_sha256']}`.",f"- Utilidades SHA-256: `{current_config['utilities_sha256']}`.","","CPU/RAM son mediciones globales del equipo; la energía GPU es una estimación basada en muestras de potencia."]
    (run/"apendice_reproducibilidad.md").write_text("\n".join(appendix)+"\n",encoding="utf-8")
    return 0

if __name__=="__main__": raise SystemExit(main())
