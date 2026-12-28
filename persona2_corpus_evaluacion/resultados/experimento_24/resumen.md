# Análisis de la corrida run_final_20261203_085952

240 diagramas · 24 textos · 40 combinaciones texto-tipo · 6 modelos

| Modelo | Válidos 1.º | Válidos final | Cob. conceptos [IC95] | Cob. relaciones [IC95] | Inventadas | Acierto tipo | s/caso |
|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 38/40 | 38/40 | 0.7 [0.633, 0.76] | 0.325 [0.265, 0.385] | 0.656 | 0.821 (56) | 72.888 |
| qwen3:8b-q4_K_M | 38/40 | 38/40 | 0.661 [0.579, 0.737] | 0.343 [0.297, 0.391] | 0.568 | 0.929 (85) | 130.447 |
| gemma4:e2b-it-q4_K_M | 34/40 | 34/40 | 0.57 [0.449, 0.68] | 0.261 [0.192, 0.329] | 0.614 | 0.837 (43) | 52.955 |
| phi4-mini:3.8b-q4_K_M | 23/40 | 26/40 | 0.332 [0.244, 0.421] | 0.129 [0.09, 0.172] | 0.786 | None (0) | 63.796 |
| llama3.1:8b-instruct-q4_K_M | 16/40 | 17/40 | 0.258 [0.159, 0.362] | 0.125 [0.062, 0.198] | 0.622 | 0.87 (23) | 137.352 |
| mistral:7b-instruct-v0.3-q4_K_M | 23/40 | 26/40 | 0.363 [0.277, 0.443] | 0.153 [0.108, 0.198] | 0.687 | 0.938 (16) | 94.722 |
| Total | 172/240 | 179/240 | 0.481 [0.436, 0.524] | 0.223 [0.198, 0.25] | 0.65 | 0.879 (223) | 92.027 |

## Contrastes

- **validez_final_todos** (n=40): Q=45.978, p=9.17720949006931e-09
  - qwen3:4b-instruct-2507-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0220 [13, 1]
  - qwen3:4b-instruct-2507-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0000 [21, 0]
  - qwen3:4b-instruct-2507-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0220 [13, 1]
  - qwen3:8b-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0376 [14, 2]
  - qwen3:8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0000 [21, 0]
  - qwen3:8b-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0220 [13, 1]
  - gemma4:e2b-it-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0063 [20, 3]
- **cobertura_conceptos_todos** (n=40): chi2=73.911, W=0.37, p=1.569816726217075e-14
  - qwen3:4b-instruct-2507-q4_K_M vs gemma4:e2b-it-q4_K_M: p_holm=0.0383 0.529
  - qwen3:4b-instruct-2507-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0001 0.872
  - qwen3:4b-instruct-2507-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0000 0.935
  - qwen3:4b-instruct-2507-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0001 0.838
  - qwen3:8b-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0004 0.802
  - qwen3:8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0001 0.862
  - qwen3:8b-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0003 0.852
  - gemma4:e2b-it-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0126 0.613
  - gemma4:e2b-it-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0022 0.711
  - gemma4:e2b-it-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0314 0.551
- **cobertura_relaciones_todos** (n=40): chi2=48.158, W=0.241, p=3.2971896677006267e-09
  - qwen3:4b-instruct-2507-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0018 0.738
  - qwen3:4b-instruct-2507-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0032 0.683
  - qwen3:4b-instruct-2507-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0036 0.692
  - qwen3:8b-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0004 0.794
  - qwen3:8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0011 0.79
  - qwen3:8b-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0019 0.711
  - gemma4:e2b-it-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0491 0.554
- **tasa_inventadas_todos** (n=7): chi2=10.576, W=0.302, p=0.06046274595604617
- **validez_final_mapa_conceptual** (n=24): Q=47.123, p=5.3619713247592125e-09
  - qwen3:4b-instruct-2507-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0001 [18, 0]
  - qwen3:8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0001 [18, 0]
  - gemma4:e2b-it-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0052 [18, 2]
  - phi4-mini:3.8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0220 [13, 1]
  - llama3.1:8b-instruct-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0220 [1, 13]
- **cobertura_conceptos_mapa_conceptual** (n=24): chi2=51.947, W=0.433, p=5.532640356821426e-10
  - qwen3:4b-instruct-2507-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0049 0.866
  - qwen3:4b-instruct-2507-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0008 0.964
  - qwen3:4b-instruct-2507-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0086 0.818
  - qwen3:8b-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0248 0.736
  - qwen3:8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0008 0.96
  - qwen3:8b-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0049 0.926
  - gemma4:e2b-it-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0098 0.802
  - llama3.1:8b-instruct-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0106 -0.895
- **cobertura_relaciones_mapa_conceptual** (n=24): chi2=42.009, W=0.35, p=5.8656373037069135e-08
  - qwen3:4b-instruct-2507-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0178 0.771
  - qwen3:4b-instruct-2507-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0048 0.848
  - qwen3:4b-instruct-2507-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0143 0.801
  - qwen3:8b-q4_K_M vs phi4-mini:3.8b-q4_K_M: p_holm=0.0088 0.804
  - qwen3:8b-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0019 0.929
  - qwen3:8b-q4_K_M vs mistral:7b-instruct-v0.3-q4_K_M: p_holm=0.0015 0.928
  - gemma4:e2b-it-q4_K_M vs llama3.1:8b-instruct-q4_K_M: p_holm=0.0169 0.821
- **tasa_inventadas_mapa_conceptual** (n=3): chi2=12.212, W=0.814, p=0.03200141176676972
- **valido_final, 40 bloques, bootstrap por texto**: pares cuyo IC95 excluye 0:
  - qwen3:4b-instruct-2507-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.3 [0.175, 0.429]
  - qwen3:4b-instruct-2507-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.525 [0.381, 0.676]
  - qwen3:4b-instruct-2507-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.3 [0.15, 0.463]
  - qwen3:8b-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.3 [0.158, 0.45]
  - qwen3:8b-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.525 [0.378, 0.684]
  - qwen3:8b-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.3 [0.167, 0.447]
  - gemma4:e2b-it-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.425 [0.205, 0.632]
  - gemma4:e2b-it-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.2 [0.026, 0.375]
  - phi4-mini:3.8b-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.225 [0.024, 0.432]
  - llama3.1:8b-instruct-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: -0.225 [-0.432, -0.024]
- **cobertura_conceptos, 40 bloques, bootstrap por texto**: pares cuyo IC95 excluye 0:
  - qwen3:4b-instruct-2507-q4_K_M − gemma4:e2b-it-q4_K_M: 0.13 [0.024, 0.242]
  - qwen3:4b-instruct-2507-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.368 [0.269, 0.471]
  - qwen3:4b-instruct-2507-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.442 [0.327, 0.559]
  - qwen3:4b-instruct-2507-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.337 [0.24, 0.434]
  - qwen3:8b-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.329 [0.208, 0.454]
  - qwen3:8b-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.403 [0.28, 0.525]
  - qwen3:8b-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.298 [0.199, 0.394]
  - gemma4:e2b-it-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.238 [0.081, 0.378]
  - gemma4:e2b-it-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.312 [0.138, 0.468]
  - gemma4:e2b-it-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.207 [0.064, 0.347]
- **cobertura_relaciones, 40 bloques, bootstrap por texto**: pares cuyo IC95 excluye 0:
  - qwen3:4b-instruct-2507-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.195 [0.118, 0.269]
  - qwen3:4b-instruct-2507-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.2 [0.094, 0.296]
  - qwen3:4b-instruct-2507-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.172 [0.1, 0.245]
  - qwen3:8b-q4_K_M − gemma4:e2b-it-q4_K_M: 0.082 [0.002, 0.164]
  - qwen3:8b-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.214 [0.155, 0.272]
  - qwen3:8b-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.218 [0.125, 0.308]
  - qwen3:8b-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.191 [0.137, 0.247]
  - gemma4:e2b-it-q4_K_M − phi4-mini:3.8b-q4_K_M: 0.132 [0.048, 0.21]
  - gemma4:e2b-it-q4_K_M − llama3.1:8b-instruct-q4_K_M: 0.136 [0.031, 0.234]
  - gemma4:e2b-it-q4_K_M − mistral:7b-instruct-v0.3-q4_K_M: 0.108 [0.042, 0.177]
