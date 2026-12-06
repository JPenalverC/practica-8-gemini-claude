# Comparación de seis condiciones en el test (30 incidencias)

Mismos 30 casos, mismo validador (`practica8/esquema.py`), JSON pedido como texto, sin JSON mode, sin reparación y sin reintentos. Una salida no válida o un error de la API cuentan como fallo.

| Condición | JSON válido | Categoría | Prioridad | Ambas | Latencia mediana | Tokens entrada | Tokens salida | Coste inferencia (30 casos) | Dónde se ejecuta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Qwen3-0.6B base | 30/30 (100.0 %) | 12/30 (40.0 %) | 6/30 (20.0 %) | **2/30 (6.7 %)** | 1.18 s | 346 | 51.8 | 0 (equipo propio) | Local, RTX 5060 Laptop (8 GB) |
| Qwen3-0.6B + few-shot (12 ej.) | 30/30 (100.0 %) | 23/30 (76.7 %) | 13/30 (43.3 %) | **10/30 (33.3 %)** | 1.13 s | 1457 | 47.3 | 0 (equipo propio) | Local, RTX 5060 Laptop (8 GB) |
| Qwen3-0.6B + LoRA | 30/30 (100.0 %) | 24/30 (80.0 %) | 27/30 (90.0 %) | **22/30 (73.3 %)** | 2.17 s | 346 | 48.5 | 0 (equipo propio) | Local, RTX 5060 Laptop (8 GB) |
| Gemini 3.1 Flash-Lite base | 30/30 (100.0 %) | 30/30 (100.0 %) | 26/30 (86.7 %) | **26/30 (86.7 %)** | 1.82 s | 298 | 51.2 | 0.0045 USD* | Google Cloud (eu) |
| Gemini 3.1 Flash-Lite ajustado | 30/30 (100.0 %) | 30/30 (100.0 %) | 28/30 (93.3 %) | **28/30 (93.3 %)** | 12.54 s | 298 | 45.2 | 0.0064 USD* | Google Cloud (eu) |
| Claude Haiku 4.5 + few-shot (12 ej.) | 30/30 (100.0 %) | 30/30 (100.0 %) | 26/30 (86.7 %) | **26/30 (86.7 %)** | 0.98 s | 1619 | 60.2 | 0.0576 USD* | API de Anthropic |

\* Coste ESTIMADO: tokens que devuelve cada API x tarifa publicada (`config/experimento.json`). No es una factura; el importe real de Google se consulta en Facturación. El ajustado usa la tarifa de endpoint ajustado (1,5 veces la del base), no la del modelo base.

## Qwen3-0.6B base

**Categoría**

| esperado \ predicho | acceso | facturacion | red | correo | hardware | software | inválido |
|---|---|---|---|---|---|---|---|
| **acceso** | 3 | · | 2 | · | · | · | · |
| **facturacion** | · | · | 5 | · | · | · | · |
| **red** | · | · | 5 | · | · | · | · |
| **correo** | · | · | 2 | 3 | · | · | · |
| **hardware** | · | · | 5 | · | · | · | · |
| **software** | · | · | 4 | · | · | 1 | · |

**Prioridad**

| esperado \ predicho | baja | media | alta | critica | inválido |
|---|---|---|---|---|---|
| **baja** | · | 2 | 7 | · | · |
| **media** | · | · | 9 | · | · |
| **alta** | · | · | 6 | · | · |
| **critica** | · | · | 6 | · | · |

## Qwen3-0.6B + few-shot (12 ej.)

**Categoría**

| esperado \ predicho | acceso | facturacion | red | correo | hardware | software | inválido |
|---|---|---|---|---|---|---|---|
| **acceso** | 5 | · | · | · | · | · | · |
| **facturacion** | · | 4 | · | · | · | 1 | · |
| **red** | · | · | 5 | · | · | · | · |
| **correo** | · | · | · | 5 | · | · | · |
| **hardware** | · | · | 3 | · | 2 | · | · |
| **software** | · | · | 3 | · | · | 2 | · |

**Prioridad**

| esperado \ predicho | baja | media | alta | critica | inválido |
|---|---|---|---|---|---|
| **baja** | 5 | 1 | 2 | 1 | · |
| **media** | 3 | 2 | 3 | 1 | · |
| **alta** | · | · | 1 | 5 | · |
| **critica** | · | 1 | · | 5 | · |

## Qwen3-0.6B + LoRA

**Categoría**

| esperado \ predicho | acceso | facturacion | red | correo | hardware | software | inválido |
|---|---|---|---|---|---|---|---|
| **acceso** | 5 | · | · | · | · | · | · |
| **facturacion** | · | 5 | · | · | · | · | · |
| **red** | · | · | 5 | · | · | · | · |
| **correo** | · | · | · | 5 | · | · | · |
| **hardware** | · | · | 1 | · | 4 | · | · |
| **software** | 1 | 2 | 2 | · | · | · | · |

**Prioridad**

| esperado \ predicho | baja | media | alta | critica | inválido |
|---|---|---|---|---|---|
| **baja** | 7 | 2 | · | · | · |
| **media** | · | 8 | 1 | · | · |
| **alta** | · | · | 6 | · | · |
| **critica** | · | · | · | 6 | · |

## Gemini 3.1 Flash-Lite base

**Categoría**

| esperado \ predicho | acceso | facturacion | red | correo | hardware | software | inválido |
|---|---|---|---|---|---|---|---|
| **acceso** | 5 | · | · | · | · | · | · |
| **facturacion** | · | 5 | · | · | · | · | · |
| **red** | · | · | 5 | · | · | · | · |
| **correo** | · | · | · | 5 | · | · | · |
| **hardware** | · | · | · | · | 5 | · | · |
| **software** | · | · | · | · | · | 5 | · |

**Prioridad**

| esperado \ predicho | baja | media | alta | critica | inválido |
|---|---|---|---|---|---|
| **baja** | 7 | 2 | · | · | · |
| **media** | 1 | 7 | 1 | · | · |
| **alta** | · | · | 6 | · | · |
| **critica** | · | · | · | 6 | · |

## Gemini 3.1 Flash-Lite ajustado

**Categoría**

| esperado \ predicho | acceso | facturacion | red | correo | hardware | software | inválido |
|---|---|---|---|---|---|---|---|
| **acceso** | 5 | · | · | · | · | · | · |
| **facturacion** | · | 5 | · | · | · | · | · |
| **red** | · | · | 5 | · | · | · | · |
| **correo** | · | · | · | 5 | · | · | · |
| **hardware** | · | · | · | · | 5 | · | · |
| **software** | · | · | · | · | · | 5 | · |

**Prioridad**

| esperado \ predicho | baja | media | alta | critica | inválido |
|---|---|---|---|---|---|
| **baja** | 8 | 1 | · | · | · |
| **media** | 1 | 8 | · | · | · |
| **alta** | · | · | 6 | · | · |
| **critica** | · | · | · | 6 | · |

## Claude Haiku 4.5 + few-shot (12 ej.)

**Categoría**

| esperado \ predicho | acceso | facturacion | red | correo | hardware | software | inválido |
|---|---|---|---|---|---|---|---|
| **acceso** | 5 | · | · | · | · | · | · |
| **facturacion** | · | 5 | · | · | · | · | · |
| **red** | · | · | 5 | · | · | · | · |
| **correo** | · | · | · | 5 | · | · | · |
| **hardware** | · | · | · | · | 5 | · | · |
| **software** | · | · | · | · | · | 5 | · |

**Prioridad**

| esperado \ predicho | baja | media | alta | critica | inválido |
|---|---|---|---|---|---|
| **baja** | 8 | 1 | · | · | · |
| **media** | 2 | 6 | 1 | · | · |
| **alta** | · | · | 6 | · | · |
| **critica** | · | · | · | 6 | · |

