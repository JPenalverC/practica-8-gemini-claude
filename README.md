# Práctica 8 — Modelos cerrados: Gemini ajustado y Claude frente a Qwen

Clasificación de incidencias de soporte de ACME (categoría + prioridad + respuesta breve en JSON) con
seis condiciones sobre **los mismos 30 casos de test** de la práctica 7:

| # | Condición | Cómo se adapta | Dónde se ejecuta |
|---|---|---|---|
| 1 | Qwen3-0.6B base | solo instrucciones | local (práctica 7) |
| 2 | Qwen3-0.6B + few-shot | instrucciones + 12 ejemplos | local (práctica 7) |
| 3 | Qwen3-0.6B + LoRA | ajuste LoRA propio | local (práctica 7) |
| 4 | Gemini 3.1 Flash-Lite base | solo instrucciones | Google Cloud |
| 5 | Gemini 3.1 Flash-Lite ajustado | **ajuste supervisado real** en Google Cloud | Google Cloud |
| 6 | Claude Haiku 4.5 + few-shot | instrucciones + los mismos 12 ejemplos | API de Anthropic |

Las filas 1-3 se reutilizan de la práctica 7 sin repetirlas: mismas respuestas guardadas, que aquí se
vuelven a validar con el mismo validador.

---

## 1. Resultado

| Condición | JSON válido | Categoría | Prioridad | **Ambas** | Latencia mediana | Tokens entrada | Tokens salida | Coste inferencia (30 casos) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B base | 30/30 | 12/30 | 6/30 | **2/30 (6,7 %)** | 1,18 s | 346 | 51,8 | 0 (equipo propio) |
| Qwen3-0.6B + few-shot (12 ej.) | 30/30 | 23/30 | 13/30 | **10/30 (33,3 %)** | 1,13 s | 1.457 | 47,3 | 0 (equipo propio) |
| Qwen3-0.6B + LoRA | 30/30 | 24/30 | 27/30 | **22/30 (73,3 %)** | 2,17 s | 346 | 48,5 | 0 (equipo propio) |
| Gemini 3.1 Flash-Lite base | 30/30 | 30/30 | 26/30 | **26/30 (86,7 %)** | 1,82 s | 298 | 51,2 | 0,0045 USD* |
| **Gemini 3.1 Flash-Lite ajustado** | 30/30 | 30/30 | 28/30 | **28/30 (93,3 %)** | 12,54 s** | 298 | 45,2 | 0,0064 USD* |
| Claude Haiku 4.5 + few-shot (12 ej.) | 30/30 | 30/30 | 26/30 | **26/30 (86,7 %)** | 0,98 s | 1.619 | 60,2 | 0,0576 USD* |

"Ambas" = categoría **y** prioridad correctas, con JSON válido. Es la métrica principal.
Tabla completa y matrices de confusión: [resultados/comparacion.md](resultados/comparacion.md) (y `.csv`).

\* Coste **estimado** = tokens que devuelve cada API × tarifa (ver apartado 6). No es una factura.
\** Ver el apartado 5: en validación el ajustado tuvo 2,2 s de mediana; en test el proveedor se ralentizó.

En validación (30 casos, usados solo para comprobar que todo funcionaba): Gemini base 22/30 (73,3 %, con
1 JSON no válido), Gemini ajustado 26/30 (86,7 %), Claude 27/30 (90,0 %).

### Lectura rápida

- **Los tres modelos remotos aciertan las 30 categorías.** Todas sus diferencias están en la prioridad.
- **El ajuste de Gemini mejora al base:** de 26 a 28 aciertos en test y de 22 a 26 en validación, con
  ~12 % menos tokens de salida (respuestas más cortas y más parecidas a las del train).
- **Claude con 12 ejemplos empata con Gemini base** en test y es el mejor en validación, sin entrenar nada,
  pero lee unos 1.600 tokens por incidencia (los 12 ejemplos van en cada llamada) frente a ~300.
- **Qwen3-0.6B + LoRA (73,3 %) queda por debajo** de cualquier modelo cerrado, aunque es gratis en
  inferencia y el control es total.
- Con 30 casos, **una incidencia equivale a 3,3 puntos**. La diferencia 28 frente a 26 son dos casos: es
  una señal coherente (se repite en validación), no una prueba estadística.

---

## 2. Qué errores quedan

Errores de prioridad en test (la categoría es correcta en todos):

| Caso | Esperado | Gemini base | Gemini ajustado | Claude |
|---|---|---|---|---|
| te-001 | correo / **baja** | media | ok | ok |
| te-002 | facturación / **media** | alta | ok | alta |
| te-008 | software / **media** | ok | ok | baja |
| te-020 | acceso / **baja** | media | media | media |
| te-024 | red / **media** | baja | baja | baja |

- **te-020** ("Tengo que identificarme otra vez en cada programa… No me impide trabajar") y **te-024**
  ("Queremos ampliar la cobertura wifi… He encontrado una forma de salir del paso") fallan en los tres
  modelos remotos y en el mismo sentido. Son casos en el límite entre dos prioridades: lo más probable es
  que la etiqueta sea discutible, no que los tres modelos se equivoquen igual por casualidad. No se ha
  cambiado ninguna etiqueta del test.
- El ajuste corrige te-001 y te-002 respecto al base: ha aprendido el criterio de prioridad del train.

---

## 3. El ajuste de Gemini (fine-tuning real)

### Datos

- Exactamente los mismos datos de la práctica 7: 240 train / 30 validación / 30 test. Los SHA-256 de
  `datos/*.jsonl` coinciden con los de la práctica 7 (`datos/manifiesto.json`) y `config.py` lo comprueba
  antes de cada ejecución.
- [convertir_gemini.py](convertir_gemini.py) pasa cada ejemplo al formato JSONL de Gemini
  (`systemInstruction` + `contents` con `parts`, roles `user` / `model`):

  ```json
  {"systemInstruction": {"role": "system", "parts": [{"text": "<prompts/basico.txt>"}]},
   "contents": [{"role": "user",  "parts": [{"text": "<incidencia>"}]},
                {"role": "model", "parts": [{"text": "{\"categoria\": ..., \"prioridad\": ..., \"respuesta\": ...}"}]}]}
  ```

- [datos/gemini/ids.json](datos/gemini/ids.json) es el archivo auxiliar: para cada línea del JSONL
  convertido, el `id` original (`tr-…`, `va-…`, `te-…`), más los SHA-256 del original y del convertido.
- **El test nunca sale del equipo para entrenar**: solo se suben train y validación al bucket
  (`se_sube_a_google: false` para test en `ids.json`). Los 12 ejemplos del few-shot salen del train y el
  código comprueba que todos sus IDs están en train.

### Trabajo de tuning

| Dato | Valor |
|---|---|
| Modelo base | `gemini-3.1-flash-lite` |
| Método | ajuste supervisado gestionado por Google (adaptador) |
| Región del tuning | `europe-west4` |
| Región de inferencia | multirregión `eu` |
| Épocas | 3 (igual que el LoRA de Qwen) |
| Tamaño de adaptador | 8 |
| Multiplicador de learning rate | 2,0 (valor por defecto de Google) |
| Ejemplos de entrenamiento | 240 (+ 30 de validación) |
| Trabajo | `projects/713385259009/locations/europe-west4/tuningJobs/2612829473187299328` |
| Modelo ajustado | `projects/713385259009/locations/eu/models/710724316194406400@1` |
| Endpoint usado para predecir | `projects/713385259009/locations/eu/endpoints/3298464514583822336` |
| Duración | creado 12:11:41 UTC, empieza 12:13:02, termina 12:46:19 (≈ 33 min) |
| Tokens facturables por época | 80.565 (× 3 épocas ≈ 241.695) |

No se probaron otros hiperparámetros: se fijaron antes de empezar en
[config/experimento.json](config/experimento.json) y el trabajo se lanzó una sola vez.

Google guarda tres checkpoints (época 2, época 3 a mitad y final). Se usa el **predeterminado (el
final)**, sin elegir checkpoint mirando el test.

### Evidencias

- [resultados/gemini_tuning/trabajo.json](resultados/gemini_tuning/trabajo.json): respuesta de Google al crear el trabajo.
- [resultados/gemini_tuning/estado_final.json](resultados/gemini_tuning/estado_final.json): estado
  `JOB_STATE_SUCCEEDED`, hiperparámetros, checkpoints, endpoint y estadísticas del dataset.
- [resultados/gemini_tuning/estimacion.json](resultados/gemini_tuning/estimacion.json): estimación de tokens y coste hecha antes de lanzar.
- Capturas de la consola de Google Cloud:
  - [01_trabajo_completado.png](capturas/01_trabajo_completado.png): `acme-soporte-p8`, supervisado sobre
    `gemini-3.1-flash-lite` en europe-west4, estado "Sin errores".
  - [02_curvas.png](capturas/02_curvas.png): precisión, número de predicciones y pérdida por paso, con los
    tres checkpoints.
  - [03_detalles.png](capturas/03_detalles.png): trabajo, modelo, región, 3 épocas, adaptador 8,
    multiplicador 2, checkpoint predeterminado 3, **0 ejemplos truncados**, datasets de train y validación.
  - [04_bucket_train.png](capturas/04_bucket_train.png) y
    [04b_bucket_validacion.png](capturas/04b_bucket_validacion.png): los dos únicos archivos subidos al
    bucket, ambos con acceso **no público**.

![Curvas del ajuste](capturas/02_curvas.png)

### ¿Hay sobreajuste?

En las curvas de la consola ([02_curvas.png](capturas/02_curvas.png)) la **pérdida de validación (rosa)
baja de forma continua** (de ~1,7 a ~0,78) junto con la de entrenamiento (azul, hasta ~0,6), y la
precisión por token en validación sube de ~0,74 a ~0,83 (entrenamiento ~0,86). Casi no baja durante la
primera época y cae sobre todo en la segunda y la tercera. Si hubiera sobreajuste, la pérdida de validación dejaría de bajar o subiría mientras la
de entrenamiento siguiera bajando. No ocurre, y además el ajustado mejora en validación y en test.

---

## 4. Protocolo (igual para todas las condiciones)

Fijado en [config/experimento.json](config/experimento.json) antes de mirar el test:

- **El JSON se pide como texto en el prompt.** Sin JSON mode, sin structured outputs, sin herramientas
  que fuercen el formato.
- **Sin reparación y sin reintentos** (`max_retries=0` en Anthropic, `attempts=1` en Google). Un JSON no
  válido o un error de la API cuentan como fallo.
- Se guarda **la respuesta original** de cada llamada en `resultados/{validacion,test}/*.jsonl`.
- **El mismo validador** de la práctica 7: [practica8/esquema.py](practica8/esquema.py) es una copia
  idéntica byte a byte (un test comprueba su SHA-256).
- Temperatura 0 y como máximo 160 tokens de salida (el mismo límite que Qwen).
- **Gemini base y Gemini ajustado reciben exactamente la misma configuración y las mismas instrucciones**
  ([prompts/basico.txt](prompts/basico.txt), que también es la `systemInstruction` del entrenamiento),
  con `thinking_level = MINIMAL`. En las 60 llamadas de test se registraron 0 tokens de pensamiento.
- Claude recibe las instrucciones básicas y los 12 ejemplos congelados en la práctica 7
  ([prompts/fewshot.json](prompts/fewshot.json)), igual que Qwen few-shot.
- [evaluar.py](evaluar.py) se niega a sobrescribir un resultado de test que ya existe: cada condición se
  evaluó en test **una sola vez**.

---

## 5. Latencia

Medida por llamada desde este equipo (Windows, conexión doméstica en España), de extremo a extremo.

- Claude Haiku 4.5: ~1 s, muy estable.
- Gemini base: ~1,8-2,1 s.
- **Gemini ajustado**: en validación 2,2 s de mediana (casi igual que el base), pero en test las primeras
  9 llamadas tardaron 2-3 s y, a partir de la décima, entre 5,5 y 25 s, sin errores. Es una ralentización del lado del
  proveedor durante esa ejecución (el endpoint ajustado acababa de desplegarse), no una propiedad del
  modelo. **No se repitió el test** para no elegir la ejecución que mejor sale; se informa tal cual.
- Qwen (práctica 7): local en la GPU, 1,1-2,2 s.

---

## 6. Costes

Se separa **entrenamiento** de **inferencia**, y no se supone que el modelo ajustado cuesta lo mismo que
el base.

### Tarifas usadas (USD por millón de tokens)

| Concepto | Tarifa | Origen |
|---|---|---|
| Claude Haiku 4.5 | 1 entrada / 5 salida | tarifa pública de Anthropic |
| Entrenamiento Gemini 3.1 Flash-Lite | 3 por millón (0,003 por 1.000 tokens) | Google |
| Predicción Gemini ajustado | 1,5 × la del base fuera de la región global | Google |
| Predicción Gemini 3.1 Flash-Lite base | 0,25 entrada / 1,50 salida | fuentes secundarias; **pendiente de confirmar** en la página oficial (no se pudo leer automáticamente) |

### Entrenamiento (una sola vez)

| | Tokens | Coste |
|---|---:|---:|
| Estimación antes de lanzar (`count_tokens`) | 247.464 | 0,74 USD |
| Tokens facturables según Google (80.565 × 3 épocas) | 241.695 | **≈ 0,73 USD** |

El importe real es el que aparece en Facturación de Google Cloud. En la consulta del mismo día
([05_facturacion_google.png](capturas/05_facturacion_google.png)) todavía figuraba 0,00 EUR: Google tarda
horas en volcar los cargos.

### Inferencia

| Condición | Test (30 casos) | Validación (30 casos) | Por cada 1.000 incidencias |
|---|---:|---:|---:|
| Gemini base | 0,0045 USD | 0,0046 USD | ≈ 0,15 USD |
| Gemini ajustado | 0,0064 USD | 0,0064 USD | ≈ 0,21 USD |
| Claude Haiku 4.5 + 12 ejemplos | 0,0576 USD | 0,0574 USD | ≈ 1,92 USD |
| Qwen (cualquier variante) | 0 | 0 | 0 en dinero; se paga en equipo propio y electricidad |

- Gemini: tokens que devuelve la API (`usage_metadata`) × tarifas de arriba. Es una **estimación**; el
  importe real está en Facturación.
- Claude: tokens que devuelve la API × tarifa pública. Se calcula en cada llamada (`coste_estimado_usd`).
- Claude es ~9 veces más caro por incidencia que Gemini ajustado, casi todo por los 12 ejemplos que viajan
  en cada llamada (~1.600 tokens de entrada frente a ~300).
- El entrenamiento (≈ 0,73 USD) se recupera frente a Claude a partir de unas
  0,73 / (1,92 − 0,21) × 1.000 ≈ **430 incidencias**.

Gasto total aproximado de la práctica en APIs: ≈ 0,73 USD de entrenamiento + unos céntimos de inferencia
en Google, y **0,12 USD en Anthropic** según su consola
([06_anthropic_gasto.png](capturas/06_anthropic_gasto.png)), que cuadra con lo calculado por tokens
(0,0574 validación + 0,0576 test + pruebas de conexión).

---

## 7. Decisión: ¿qué modelo usaría ACME?

| Criterio | Qwen + LoRA | Gemini ajustado | Claude + few-shot |
|---|---|---|---|
| Calidad (test) | 73,3 % | **93,3 %** | 86,7 % |
| Coste por 1.000 incidencias | 0 (equipo propio) | ≈ 0,21 USD + 0,73 USD una vez | ≈ 1,92 USD |
| Control | **total**: pesos propios, datos sin salir de casa | medio: adaptador en Google, sin acceso a los pesos | bajo: solo el prompt |
| Esfuerzo para cambiar algo | reentrenar en local | reentrenar (≈ 33 min, ≈ 0,73 USD) | editar los ejemplos |

**Elección: Gemini 3.1 Flash-Lite ajustado**, porque es el que más acierta (en validación y en test),
cuesta muy poco por incidencia y el entrenamiento se amortiza enseguida. Condiciones:

- La latencia del endpoint ajustado debe vigilarse (en test hubo picos de 11-25 s).
- Si los datos de las incidencias no pueden salir de la empresa, la opción es **Qwen + LoRA**, aceptando
  20 puntos menos de acierto, o un modelo abierto más grande.
- **Claude + few-shot** es la mejor opción para empezar o para cambiar criterios a menudo: no hay que
  entrenar y en validación fue el mejor, pero a este volumen cuesta unas 9 veces más.

---

## 8. Estructura

```
config/experimento.json      protocolo, hiperparámetros del tuning y tarifas
datos/                       train/validación/test de la práctica 7 (sin cambios) + manifiesto
datos/gemini/                JSONL convertido a formato Gemini + ids.json (línea -> id original)
prompts/                     instrucciones básicas y 12 ejemplos few-shot (de la práctica 7)
practica8/                   config, prompts, validador, clientes de Gemini y Claude
convertir_gemini.py          conversor al formato de Gemini
gemini_tuning.py             estimar coste, subir datos, crear y consultar el trabajo de tuning
comprobar_conexion.py        prueba mínima de las dos APIs
evaluar.py                   evaluar una condición en validación o test
comparar.py                  tabla de seis condiciones + matrices de confusión
resultados/                  respuestas originales, resúmenes, evidencias del tuning y comparación
resultados/qwen_s7/          respuestas de Qwen de la práctica 7 (reutilizadas)
tests/                       10 pruebas sin conexión (datos, conversor, validador, prompts)
capturas/                    capturas de la consola de Google Cloud
```

---

## 9. Cómo reproducirlo

### Requisitos

- Python 3.12 y un entorno virtual:

  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.lock
  ```

- **Google Cloud**: un proyecto con facturación de pago activada (la prueba gratuita devuelve 403 con
  Gemini 3.1), la API de Vertex AI habilitada, Google Cloud CLI instalado y credenciales locales:

  ```powershell
  gcloud auth login
  gcloud config set project TU_PROYECTO
  gcloud auth application-default login
  ```

- **Anthropic**: una clave de API con saldo.
- Copiar `.env.example` a `.env` y rellenar proyecto, bucket y clave de Anthropic. `.env` no se sube nunca
  al repositorio.

Se usa `anthropic==1.17.0` (versión de API 2023-06-01) porque permite enviar `temperature=0`, igual que al
resto de condiciones.

### Pasos

```powershell
python -m unittest discover -s tests          # 10 pruebas sin conexión
python convertir_gemini.py                    # datos/gemini/*.jsonl + ids.json
python comprobar_conexion.py                  # una llamada mínima a Gemini y a Claude

python gemini_tuning.py estimar --precio 3    # cuenta tokens y estima el coste del tuning
python gemini_tuning.py subir                 # sube train y validación (nunca test) al bucket
python gemini_tuning.py crear                 # crea el trabajo (cuesta dinero; pide confirmación)
python gemini_tuning.py estado                # cuando termine: guarda estado_final.json y el endpoint
#   -> copiar GEMINI_TUNED_ENDPOINT en .env

python evaluar.py --condicion gemini_base     --split validacion
python evaluar.py --condicion gemini_ajustado --split validacion
python evaluar.py --condicion claude_fewshot  --split validacion
python evaluar.py --condicion gemini_base     --split test
python evaluar.py --condicion gemini_ajustado --split test
python evaluar.py --condicion claude_fewshot  --split test

python comparar.py                            # resultados/comparacion.md y .csv
```

---

## 10. Limitaciones

- 30 casos de test: cada incidencia vale 3,3 puntos y los intervalos de confianza son amplios.
- La latencia es de una sola ejecución desde una conexión doméstica; el pico del ajustado en test no se
  puede separar del estado del servicio en ese momento.
- El precio de inferencia de Gemini base no se ha podido confirmar en la página oficial; el coste de
  inferencia de Gemini es una estimación y el dato real está en Facturación.
- Un solo trabajo de tuning con hiperparámetros fijos: no se sabe si con otros valores el resultado
  cambiaría.
- Las etiquetas de prioridad de algunos casos (te-020, te-024) parecen ambiguas.
- No se ha probado la ampliación opcional de structured outputs: todos los resultados son con el JSON
  pedido como texto.

## 11. Limpieza tras la entrega

El trabajo creó tres endpoints en `eu` (uno por checkpoint) y un bucket privado. Cuando la práctica esté
corregida conviene borrarlos desde la consola (o desde *Modelos ajustados* / *Cloud Storage*) para que no
queden recursos activos.
