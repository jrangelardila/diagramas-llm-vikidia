# Corrida original frente a corrida focalizada (mismos 36 casos)

Comparación descriptiva; las dos corridas difieren en generador, instrucciones y parámetros.

| Corrida | n | json_ok | valido_1 | valido_final | cob_conceptos | cob_relaciones | cob_conceptos_validos | cob_relaciones_validos | precision | no_respaldadas | segundos | tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| original | 36 | 26 | 22 | 25 | 0.47 | 0.201 | 0.677 | 0.289 | 0.786 | 0.698 | 101.762 | 1864.472 |
| focalizada | 36 | 35 | 32 | 33 | 0.634 | 0.367 | 0.691 | 0.4 | 0.724 | 0.567 | 54.108 | 1901.528 |

## Por modelo

| Modelo | Corrida | n | json_ok | valido_1 | valido_final | cob_conceptos | cob_relaciones | cob_conceptos_validos | cob_relaciones_validos | precision | no_respaldadas | segundos | tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | original | 6 | 6 | 6 | 6 | 0.721 | 0.318 | 0.721 | 0.318 | 0.767 | 0.644 | 64.541 | 1728.333 |
| qwen3:4b-instruct-2507-q4_K_M | focalizada | 6 | 6 | 6 | 6 | 0.689 | 0.28 | 0.689 | 0.28 | 0.632 | 0.699 | 33.211 | 1284.667 |
| qwen3:8b-q4_K_M | original | 6 | 5 | 5 | 5 | 0.611 | 0.321 | 0.733 | 0.385 | 0.832 | 0.52 | 179.091 | 1982.333 |
| qwen3:8b-q4_K_M | focalizada | 6 | 6 | 6 | 6 | 0.859 | 0.644 | 0.859 | 0.644 | 0.814 | 0.378 | 81.662 | 2415.333 |
| gemma4:e2b-it-q4_K_M | original | 6 | 2 | 5 | 5 | 0.644 | 0.233 | 0.773 | 0.279 | 0.676 | 0.757 | 50.427 | 1457.5 |
| gemma4:e2b-it-q4_K_M | focalizada | 6 | 5 | 5 | 5 | 0.588 | 0.266 | 0.706 | 0.319 | 0.761 | 0.662 | 23.837 | 1250.333 |
| phi4-mini:3.8b-q4_K_M | original | 6 | 1 | 3 | 5 | 0.509 | 0.159 | 0.611 | 0.191 | 0.757 | 0.929 | 94.899 | 3152.667 |
| phi4-mini:3.8b-q4_K_M | focalizada | 6 | 6 | 5 | 5 | 0.39 | 0.27 | 0.468 | 0.324 | 0.72 | 0.567 | 58.859 | 2938.167 |
| llama3.1:8b-instruct-q4_K_M | original | 6 | 6 | 1 | 1 | 0.051 | 0.026 | 0.308 | 0.154 | 1.0 | 0.75 | 131.137 | 1533.667 |
| llama3.1:8b-instruct-q4_K_M | focalizada | 6 | 6 | 5 | 5 | 0.708 | 0.45 | 0.849 | 0.54 | 0.699 | 0.502 | 67.195 | 1714.0 |
| mistral:7b-instruct-v0.3-q4_K_M | original | 6 | 6 | 2 | 3 | 0.283 | 0.15 | 0.567 | 0.299 | 0.909 | 0.6 | 90.476 | 1332.333 |
| mistral:7b-instruct-v0.3-q4_K_M | focalizada | 6 | 6 | 5 | 6 | 0.567 | 0.292 | 0.567 | 0.292 | 0.721 | 0.597 | 59.883 | 1806.667 |
