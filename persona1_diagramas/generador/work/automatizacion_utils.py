#!/usr/bin/env python3
"""Ejecuta un piloto reproducible de generación Mermaid mediante la API local de Ollama."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


MODELOS = [
    "qwen3:4b-instruct-2507-q4_K_M",
    "qwen3:8b",
    "mistral:latest",
    "gemma4:e2b-it-q4_K_M",
    "phi4-mini:latest",
    "llama3.1:8b",
]
TIPOS_MERMAID = {
    "flowchart", "graph", "sequencediagram", "classdiagram", "statediagram",
    "erdiagram", "journey", "gantt", "pie", "mindmap", "timeline",
    "gitgraph", "quadrantchart", "xychart-beta", "sankey-beta", "block-beta",
}
TIPOS_DIAGRAMA_ES = {
    "flujo": "un diagrama de flujo",
    "secuencia": "un diagrama de secuencia",
    "mapa_conceptual": "un mapa conceptual",
    "esquema_jerarquico": "un esquema jerárquico",
}


def timestamp() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def slug(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    return value.strip("._-") or "sin_nombre"


def load_records(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    records = data.get("textos") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise ValueError("El JSON debe contener una lista en la clave 'textos'.")
    result = {}
    for row in records:
        if isinstance(row, dict) and row.get("id") and row.get("texto"):
            result[str(row["id"]).upper()] = row
    if not result:
        raise ValueError("No se encontraron registros con id y texto.")
    return result


def extract_mermaid(response: str) -> str | None:
    fenced = re.findall(r"```(?:mermaid)?\s*\r?\n(.*?)```", response, flags=re.I | re.S)
    if fenced:
        return "\n\n".join(block.strip() for block in fenced if block.strip()) + "\n"
    lines = response.replace("\r\n", "\n").splitlines()
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        header = line.strip().split(maxsplit=1)[0].lower().rstrip(";")
        if header in TIPOS_MERMAID:
            return "\n".join(lines[index:]).strip() + "\n"
    return None


def ollama_generate(base_url: str, model: str, prompt: str, options: dict[str, Any]) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/api/generate"
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False, "options": options}).encode("utf-8")
    request = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=1800) as response:
        return json.loads(response.read().decode("utf-8"))


class ResourceSampler:
    """Muestrea procesos Ollama y uso total de GPU cuando hay utilidades disponibles."""

    def __init__(self, base_url: str, model: str) -> None:
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.peak_rss = 0
        self.peak_cpu = 0.0
        self.peak_gpu = 0
        self.peak_gpu_power = 0.0
        self.gpu_energy_wh = 0.0
        self.last_gpu_sample_time: float | None = None
        self.last_gpu_power: float | None = None
        self.system_cpu_peak = 0.0
        self.system_ram_peak = 0
        self.system_ram_peak_percent = 0.0
        self.windows_cpu_previous = None
        self.model_size_peak = 0
        self.model_vram_peak = 0
        self.psutil = None
        try:
            import psutil  # type: ignore
            self.psutil = psutil
        except Exception:
            pass

    def _sample(self) -> None:
        while not self.stop_event.wait(1.0):
            if self.psutil:
                try:
                    self.system_cpu_peak = max(self.system_cpu_peak, float(self.psutil.cpu_percent(interval=None)))
                    memory = self.psutil.virtual_memory()
                    self.system_ram_peak = max(self.system_ram_peak, int(memory.used))
                    self.system_ram_peak_percent = max(self.system_ram_peak_percent, float(memory.percent))
                except Exception:
                    pass
                for proc in self.psutil.process_iter(["name", "memory_info", "cpu_percent"]):
                    try:
                        if "ollama" in (proc.info.get("name") or "").lower():
                            self.peak_rss = max(self.peak_rss, proc.info["memory_info"].rss)
                            self.peak_cpu = max(self.peak_cpu, float(proc.info.get("cpu_percent") or 0))
                    except (self.psutil.NoSuchProcess, self.psutil.AccessDenied, TypeError):
                        continue
            elif os.name == "nt":
                try:
                    from monitor_sistema_windows import system_cpu_and_memory
                    cpu, used_mb, _total_mb, percent, self.windows_cpu_previous = system_cpu_and_memory(self.windows_cpu_previous)
                    if cpu is not None:
                        self.system_cpu_peak = max(self.system_cpu_peak, cpu)
                    self.system_ram_peak = max(self.system_ram_peak, int(used_mb * 1024 * 1024))
                    self.system_ram_peak_percent = max(self.system_ram_peak_percent, percent)
                except Exception:
                    pass
            try:
                request = urllib.request.Request(self.base_url + "/api/ps", method="GET")
                with urllib.request.urlopen(request, timeout=2) as response:
                    loaded = json.loads(response.read().decode("utf-8")).get("models", [])
                for item in loaded:
                    if item.get("name") == self.model or item.get("model") == self.model:
                        self.model_size_peak = max(self.model_size_peak, int(item.get("size", 0)))
                        self.model_vram_peak = max(self.model_vram_peak, int(item.get("size_vram", 0)))
            except Exception:
                pass
            nvidia = shutil.which("nvidia-smi")
            if nvidia:
                try:
                    out = subprocess.run(
                        [nvidia, "--query-gpu=memory.used,power.draw", "--format=csv,noheader,nounits"],
                        capture_output=True, text=True, timeout=3, check=True,
                    ).stdout
                    memory_values = []
                    power_values = []
                    for line in out.splitlines():
                        parts = [part.strip() for part in line.split(",")]
                        if parts and parts[0].isdigit():
                            memory_values.append(int(parts[0]))
                        if len(parts) > 1:
                            try:
                                power_values.append(float(parts[1]))
                            except ValueError:
                                pass
                    self.peak_gpu = max(self.peak_gpu, max(memory_values, default=0))
                    if power_values:
                        current_power = sum(power_values)
                        self.peak_gpu_power = max(self.peak_gpu_power, current_power)
                        sample_time = time.monotonic()
                        if self.last_gpu_sample_time is not None and self.last_gpu_power is not None:
                            elapsed = sample_time - self.last_gpu_sample_time
                            self.gpu_energy_wh += ((current_power + self.last_gpu_power) / 2.0) * elapsed / 3600.0
                        self.last_gpu_sample_time = sample_time
                        self.last_gpu_power = current_power
                except Exception:
                    pass

    def start(self) -> None:
        if self.psutil or shutil.which("nvidia-smi") or os.name == "nt":
            self.thread = threading.Thread(target=self._sample, daemon=True)
            self.thread.start()

    def stop(self) -> dict[str, Any]:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=4)
        return {
            "ollama_peak_rss_mb": round(self.peak_rss / (1024 * 1024), 1) if self.psutil else None,
            "ollama_peak_cpu_percent": round(self.peak_cpu, 1) if self.psutil else None,
            "system_peak_cpu_percent": round(self.system_cpu_peak, 1) if self.psutil else None,
            "system_peak_ram_used_mb": round(self.system_ram_peak / (1024 * 1024), 1) if self.system_ram_peak else None,
            "system_peak_ram_percent": round(self.system_ram_peak_percent, 1) if self.system_ram_peak_percent else None,
            "ollama_model_size_mb": round(self.model_size_peak / (1024 * 1024), 1) if self.model_size_peak else None,
            "ollama_model_vram_mb": round(self.model_vram_peak / (1024 * 1024), 1) if self.model_vram_peak else None,
            "gpu_peak_memory_mb_max_device": self.peak_gpu if shutil.which("nvidia-smi") else None,
            "gpu_peak_power_w": round(self.peak_gpu_power, 1) if self.peak_gpu_power else None,
            "gpu_energy_estimated_wh": round(self.gpu_energy_wh, 4) if self.peak_gpu_power else None,
            "resource_sampling": "Métricas de sistema son picos globales; VRAM Ollama por API cuando disponible; nvidia-smi mide GPU total.",
        }


def render(mmdc: str, source: Path, destination: Path) -> tuple[bool, str, float]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    try:
        if mmdc.lower().endswith(".ps1"):
            shell = shutil.which("pwsh") or shutil.which("powershell") or "powershell.exe"
            command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", mmdc, "-i", str(source), "-o", str(destination)]
        else:
            command = [mmdc, "-i", str(source), "-o", str(destination)]
        proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        elapsed = time.perf_counter() - started
        output = (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode == 0 and destination.exists(), output, elapsed
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}", time.perf_counter() - started


def find_mmdc() -> str:
    found = shutil.which("mmdc")
    if found:
        return found
    if os.name == "nt":
        powershell = shutil.which("powershell") or shutil.which("pwsh")
        if powershell:
            try:
                result = subprocess.run(
                    [powershell, "-NoProfile", "-Command", "(Get-Command mmdc -ErrorAction SilentlyContinue).Source"],
                    capture_output=True, text=True, timeout=10,
                )
                resolved = result.stdout.strip()
                if result.returncode == 0 and resolved and Path(resolved).exists():
                    return resolved
            except Exception:
                pass
        candidate = Path(os.environ.get("APPDATA", "")) / "npm" / "mmdc.ps1"
        if candidate.exists():
            return str(candidate)
    raise FileNotFoundError("No se encontró Mermaid CLI (mmdc). Instálalo y confirma que 'mmdc --version' responde.")


def repair_prompt(original: str, error: str) -> str:
    return (
        "Corrige únicamente la sintaxis Mermaid del código siguiente para que Mermaid CLI lo pueda representar. "
        "Conserva todos los conceptos, etiquetas, relaciones y dirección de las flechas; no añadas ni elimines contenido. "
        "Devuelve exclusivamente el código Mermaid, sin explicaciones ni bloques Markdown.\n\n"
        f"Error del validador:\n{error[:5000]}\n\nCódigo original:\n{original}"
    )


def is_mermaid_syntax_error(message: str) -> bool:
    """No pidas una reparación al modelo por fallos de Chrome, permisos o instalación."""
    return bool(re.search(r"parse error|lexical error|parser\.parseerror|expecting ['\"]|syntax error", message, flags=re.I))


def numeric_sum(items: list[dict[str, Any]], key: str) -> float:
    return sum(float(row[key]) for row in items if isinstance(row.get(key), (int, float)))


def numeric_mean(items: list[dict[str, Any]], key: str) -> float | None:
    values = [float(row[key]) for row in items if isinstance(row.get(key), (int, float))]
    return sum(values) / len(values) if values else None



