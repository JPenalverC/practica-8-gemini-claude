# ============================================================
# TABLA DE SEIS CONDICIONES SOBRE LOS MISMOS 30 CASOS DE TEST
#
#   Qwen base, Qwen few-shot, Qwen LoRA  -> resultados de la práctica 7 (resultados/qwen_s7/),
#                                           reutilizados: mismos datos, prompts y validador.
#   Gemini base, Gemini ajustado, Claude -> resultados/test/ (evaluar.py)
#
# Las métricas se RECALCULAN aquí a partir de las respuestas originales con el mismo validador,
# para que las seis condiciones se midan exactamente igual.
#
# Ejecutar:  python comparar.py   -> resultados/comparacion.md y resultados/comparacion.csv
# ============================================================

import csv
from statistics import median

from practica8.config import CARPETA_RESULTADOS, TARIFAS, cargar_jsonl, cargar_split
from practica8.esquema import CATEGORIAS, PRIORIDADES, validar

# (nombre, archivo, dónde se ejecuta, tarifa para estimar el coste de inferencia)
CONDICIONES = [
    ("Qwen3-0.6B base", "qwen_s7/basico.jsonl", "Local, RTX 5060 Laptop (8 GB)", None),
    ("Qwen3-0.6B + few-shot (12 ej.)", "qwen_s7/fewshot.jsonl", "Local, RTX 5060 Laptop (8 GB)", None),
    ("Qwen3-0.6B + LoRA", "qwen_s7/lora.jsonl", "Local, RTX 5060 Laptop (8 GB)", None),
    ("Gemini 3.1 Flash-Lite base", "test/gemini_base.jsonl", "Google Cloud (eu)", "gemini-3.1-flash-lite"),
    ("Gemini 3.1 Flash-Lite ajustado", "test/gemini_ajustado.jsonl", "Google Cloud (eu)", "gemini-3.1-flash-lite-ajustado"),
    ("Claude Haiku 4.5 + few-shot (12 ej.)", "test/claude_fewshot.jsonl", "API de Anthropic", "claude-haiku-4-5"),
]


def evaluar_filas(filas, test):
    """Vuelve a validar cada respuesta original con el validador único."""
    esperado = {c["id"]: c for c in test}
    if sorted(f["id"] for f in filas) != sorted(esperado):
        raise SystemExit("El lote no contiene exactamente los 30 casos del test")
    salida = []
    for f in filas:
        caso = esperado[f["id"]]
        original = f.get("salida_original")
        valida, obj, _ = validar(original) if original is not None else (False, None, "error")
        salida.append({**f, "_valida": valida,
                       "_cat": obj["categoria"] if valida else None, "_pri": obj["prioridad"] if valida else None,
                       "_cat_ok": valida and obj["categoria"] == caso["categoria"],
                       "_pri_ok": valida and obj["prioridad"] == caso["prioridad"]})
    return salida


def fila_tabla(nombre, filas, hardware, tarifa):
    """Coste de inferencia ESTIMADO = tokens devueltos por el proveedor x tarifa publicada (no es una factura)."""
    n = len(filas)
    tokens = [f for f in filas if f.get("tokens_entrada") is not None]
    t = TARIFAS.get(tarifa) if tarifa else None
    costes = [(f["tokens_entrada"] * t["entrada"] + f["tokens_salida"] * t["salida"]) / 1_000_000
              if t and f.get("tokens_entrada") is not None else None for f in filas]
    return {
        "condicion": nombre,
        "json_valido": sum(f["_valida"] for f in filas),
        "categoria": sum(f["_cat_ok"] for f in filas),
        "prioridad": sum(f["_pri_ok"] for f in filas),
        "ambas": sum(f["_cat_ok"] and f["_pri_ok"] for f in filas),
        "casos": n,
        "latencia_mediana_s": round(median(f["duracion_s"] for f in filas), 2),
        "tokens_entrada_medios": round(sum(f["tokens_entrada"] for f in tokens) / len(tokens)) if tokens else None,
        "tokens_salida_medios": round(sum(f["tokens_salida"] for f in tokens) / len(tokens), 1) if tokens else None,
        "coste_inferencia_usd": round(sum(costes), 4) if all(c is not None for c in costes) else None,
        "hardware_proveedor": hardware,
    }


def matriz(filas, campo_real, campo_pred, valores):
    cab = "| esperado \\ predicho | " + " | ".join(valores) + " | inválido |"
    lineas = [cab, "|---" * (len(valores) + 2) + "|"]
    for v in valores:
        cuenta = [sum(1 for f in filas if f["esperado"][campo_real] == v and f[campo_pred] == p) for p in valores]
        invalidos = sum(1 for f in filas if f["esperado"][campo_real] == v and not f["_valida"])
        lineas.append(f"| **{v}** | " + " | ".join(str(c) if c else "·" for c in cuenta) + f" | {invalidos or '·'} |")
    return "\n".join(lineas)


def pct(x, n):
    return f"{x}/{n} ({100 * x / n:.1f} %)"


def main():
    test = cargar_split("test")
    tabla, detalle, pendientes = [], [], []
    for nombre, archivo, hardware, tarifa in CONDICIONES:
        ruta = CARPETA_RESULTADOS / archivo
        if not ruta.exists():
            pendientes.append(nombre)
            continue
        filas = evaluar_filas(cargar_jsonl(ruta), test)
        tabla.append(fila_tabla(nombre, filas, hardware, tarifa))
        detalle.append(f"## {nombre}\n\n**Categoría**\n\n{matriz(filas, 'categoria', '_cat', CATEGORIAS)}\n\n"
                       f"**Prioridad**\n\n{matriz(filas, 'prioridad', '_pri', PRIORIDADES)}\n")

    md = ["# Comparación de seis condiciones en el test (30 incidencias)\n",
          "Mismos 30 casos, mismo validador (`practica8/esquema.py`), JSON pedido como texto, sin JSON mode, "
          "sin reparación y sin reintentos. Una salida no válida o un error de la API cuentan como fallo.\n",
          "| Condición | JSON válido | Categoría | Prioridad | Ambas | Latencia mediana | Tokens entrada | Tokens salida | Coste inferencia (30 casos) | Dónde se ejecuta |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for t in tabla:
        n = t["casos"]
        coste = (f"{t['coste_inferencia_usd']:.4f} USD*" if t["coste_inferencia_usd"] is not None
                 else "0 (equipo propio)" if t["hardware_proveedor"].startswith("Local") else "sin dato")
        md.append(f"| {t['condicion']} | {pct(t['json_valido'], n)} | {pct(t['categoria'], n)} | {pct(t['prioridad'], n)} | "
                  f"**{pct(t['ambas'], n)}** | {t['latencia_mediana_s']} s | {t['tokens_entrada_medios']} | "
                  f"{t['tokens_salida_medios']} | {coste} | {t['hardware_proveedor']} |")
    md.append("\n\\* Coste ESTIMADO: tokens que devuelve cada API x tarifa publicada (`config/experimento.json`). "
              "No es una factura; el importe real de Google se consulta en Facturación. El ajustado usa la tarifa "
              "de endpoint ajustado (1,5 veces la del base), no la del modelo base.")
    if pendientes:
        md.append("\nPendientes (aún sin resultados): " + ", ".join(pendientes))
    md.append("\n" + "\n".join(detalle))
    (CARPETA_RESULTADOS / "comparacion.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    with (CARPETA_RESULTADOS / "comparacion.csv").open("w", encoding="utf-8", newline="") as f:
        if tabla:
            w = csv.DictWriter(f, fieldnames=list(tabla[0]))
            w.writeheader()
            w.writerows(tabla)
    print("\n".join(md[:4 + len(tabla) + (2 if pendientes else 0)]))


if __name__ == "__main__":
    main()
