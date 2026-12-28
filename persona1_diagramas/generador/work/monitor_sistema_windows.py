"""Muestrea CPU/RAM de Windows durante una corrida, sin paquetes externos."""

from __future__ import annotations

import argparse
import csv
import ctypes
import datetime as dt
import time
from pathlib import Path


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

    def value(self) -> int:
        return (self.dwHighDateTime << 32) | self.dwLowDateTime


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32),
        ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    ]


def system_cpu_and_memory(previous: tuple[int, int, int] | None) -> tuple[float | None, float, float, float, tuple[int, int, int]]:
    idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise OSError("Windows GetSystemTimes no pudo leer los contadores del sistema")
    current = (idle.value(), kernel.value(), user.value())
    cpu = None
    if previous is not None:
        idle_delta = current[0] - previous[0]
        total_delta = (current[1] - previous[1]) + (current[2] - previous[2])
        if total_delta > 0:
            cpu = max(0.0, min(100.0, 100.0 * (1 - idle_delta / total_delta)))
    memory = MEMORYSTATUSEX()
    memory.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise OSError("Windows GlobalMemoryStatusEx no pudo leer la memoria")
    total_mb = memory.ullTotalPhys / (1024 * 1024)
    used_mb = (memory.ullTotalPhys - memory.ullAvailPhys) / (1024 * 1024)
    return cpu, used_mb, total_mb, float(memory.dwMemoryLoad), current


def completed_rows(path: Path) -> int:
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as handle:
            return sum(1 for _ in csv.DictReader(handle))
    except (OSError, UnicodeError):
        return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--expected-rows", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    run_dir = Path(args.run_dir).resolve()
    result_file = run_dir / "resultados.csv"
    output_file = run_dir / "metricas_sistema.csv"
    fields = ["timestamp_local", "cpu_sistema_percent", "ram_usada_mb", "ram_total_mb", "ram_usada_percent"]
    previous = None
    started = time.monotonic()
    first = True
    with output_file.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        while time.monotonic() - started < 3600:
            try:
                cpu, used, total, percent, previous = system_cpu_and_memory(previous)
                writer.writerow({
                    "timestamp_local": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "cpu_sistema_percent": round(cpu, 1) if cpu is not None else "",
                    "ram_usada_mb": round(used, 1), "ram_total_mb": round(total, 1),
                    "ram_usada_percent": round(percent, 1),
                })
                handle.flush()
                if first:
                    print(f"Muestreo CPU/RAM iniciado: {output_file}", flush=True)
                    first = False
            except Exception as exc:
                print(f"No se pudieron leer contadores de Windows: {exc}", flush=True)
                return 2
            if completed_rows(result_file) >= args.expected_rows and (run_dir / "resumen_corrida.md").exists():
                break
            time.sleep(max(0.2, args.interval))
    print(f"Muestreo finalizado: {output_file}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
