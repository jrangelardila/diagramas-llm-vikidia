# Datos para el apéndice de reproducibilidad

- Corpus versión 2.0, SHA-256: `3ba240297d9c94e0bdd61507f7c860ec305e53c17b22ab5fdf608fdc18695837`.
- Esquema JSON, SHA-256: `91110c251c99c054b5fa37ca40718bf36ad25d50ac061c7ef78bde9574dc1856`.
- Diseño: 24 textos de evaluación, 40 combinaciones texto-tipo, 6 modelos, 1 repetición(es) (semillas definidas en configuracion.json); 240 generaciones iniciales previstas.
- Modelos/digest: `{"qwen3:4b-instruct-2507-q4_K_M": "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0", "qwen3:8b-q4_K_M": "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41", "gemma4:e2b-it-q4_K_M": "b37049369adfe3d2b653af0ab301a062ca5cbe96ace6aa0d3f2559ee9b563fc2", "phi4-mini:3.8b-q4_K_M": "78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753", "llama3.1:8b-instruct-q4_K_M": "46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e", "mistral:7b-instruct-v0.3-q4_K_M": "6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf"}`.
- Ollama: `0.40.19`; Mermaid CLI: `12.0.0`.
- Python: `3.12.16 (main, Oct 26 2026, 14:10:56) [MSC v.1944 64 bit (AMD64)]`; paquetes: `{"psutil": "no instalado", "jsonschema": "no instalado", "openpyxl": "3.1.5"}`.
- Parámetros: temperatura 0,2; top-p 0,9; contexto 8192; máximo 2048 tokens por llamada; `think=false`; hasta dos reparaciones Mermaid.
- Hardware: `{"os": "Windows-11-10.0.26300-SP0", "processor": "Intel64 Family 6 Model 154 Stepping 3, GenuineIntel", "logical_cpus": 16, "ram_total_mb": "", "gpu": ["NVIDIA GeForce RTX 4060 Laptop GPU, 8188"]}`.
- Prompts (SHA-256):
  - `esquema_jerarquico.txt`: `975767470a7ceab30f00b7d29d70c0dee5a2ab3a4eebf519e3a8c7d00bfc54f1`.
  - `extraer_estructura.txt`: `f7e148d0d90e749cd3a23cbc20a7f1b38dfa766ac55a8263e1c20e5f911b0c55`.
  - `flujo.txt`: `619a1e8fa672d17f82a9feedf9c87337934cb965d40c10578790a280a02a3f12`.
  - `mapa_conceptual.txt`: `615b7da1e07d31acc2bbc7fb29fe95caad357e0efc84763d0b327f3e6c2a45c2`.
  - `secuencia.txt`: `9828c09c4a4a5aef504692e19921cf94b9cb2c918e3072a73a2fd383bcc2f1e9`.
- Generador SHA-256: `cf69f6878f7e35690df913c098516abb1c1aa086fc5e4e0be2e1b7e14a330b8a`.
- Utilidades SHA-256: `3afb65648bc86d612812eb37585a7d49bc8cfefd18d9c607447ba818d9dd2427`.

CPU/RAM son mediciones globales del equipo; la energía GPU es una estimación basada en muestras de potencia.
