# Dependencias

## Análisis (`persona2_corpus_evaluacion/scripts`)

Python 3.15.2 y los paquetes de `requirements.txt` (`pip install -r requirements.txt`):
NumPy 2.5.5, SciPy 1.18.1, openpyxl 3.1.5 y jsonschema 4.26.0.

## Generación (`persona1_diagramas/generador`)

| Dependencia | Versión |
|---|---|
| Sistema | Windows 11 y PowerShell |
| Python | 3.12.16 (solo biblioteca estándar) |
| Ollama | 0.40.19 (corrida principal); 0.40.25 (corrida complementaria) |
| `@mermaid-js/mermaid-cli` (`mmdc`) | 12.0.0, con Node.js y Chromium |
| `nvidia-smi` | controlador NVIDIA 621.47 |

## Modelos (Ollama, Q4_K_M)

| Etiqueta | *Digest* |
|---|---|
| `qwen3:4b-instruct-2507-q4_K_M` | `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0` |
| `qwen3:8b-q4_K_M` | `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41` |
| `gemma4:e2b-it-q4_K_M` | `b37049369adfe3d2b653af0ab301a062ca5cbe96ace6aa0d3f2559ee9b563fc2` |
| `phi4-mini:3.8b-q4_K_M` | `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753` |
| `llama3.1:8b-instruct-q4_K_M` | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` |
| `mistral:7b-instruct-v0.3-q4_K_M` | `6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf` |
