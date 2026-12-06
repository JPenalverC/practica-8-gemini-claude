# ============================================================
# EVALUACIÓN DE UNA CONDICIÓN SOBRE VALIDACIÓN O TEST
#
#   gemini_base     : gemini-3.1-flash-lite + instrucciones básicas
#   gemini_ajustado : endpoint del modelo ajustado + las MISMAS instrucciones y configuración
#   claude_fewshot  : Claude Haiku 4.5 + instrucciones básicas + 12 ejemplos del train (v2 de la P7)
#
# Protocolo (igual que la práctica 7): JSON pedido como texto, sin JSON mode, sin herramientas,
# sin reparación y sin reintentos. Se guarda la respuesta ORIGINAL y se aplica el mismo validador.
# Un error de la API o una salida no válida cuenta como fallo.
#
# Ejemplos:
#   python evaluar.py --condicion gemini_base --split validacion
#   python evaluar.py --condicion gemini_ajustado --split test
#   python evaluar.py --condicion claude_fewshot --split test
# ============================================================

import argparse
import json
from datetime import datetime, timezone
from statistics import median

from practica8 import claude, gemini
from practica8.config import (CARPETA_RESULTADOS, GEMINI, PROTOCOLO, cargar_split, modelo_claude,
                              modelo_gemini_base, variable, verificar_datos)
from practica8.esquema import validar
from practica8.prompts import cargar_fewshot, mensajes_basicos, mensajes_fewshot

CONDICIONES = ("gemini_base", "gemini_ajustado", "claude_fewshot")


def metricas(filas):
    n = len(filas)
    con_tokens = [f for f in filas if f["tokens_entrada"] is not None]
    costes = [f.get("coste_estimado_usd") for f in filas]
    return {
        "casos": n,
        "errores_api": sum(f["error_api"] is not None for f in filas),
        "json_valido_pct": round(100 * sum(f["json_valido"] for f in filas) / n, 1),
        "categoria_pct": round(100 * sum(f["categoria_ok"] for f in filas) / n, 1),
        "prioridad_pct": round(100 * sum(f["prioridad_ok"] for f in filas) / n, 1),
        "ambas_pct": round(100 * sum(f["categoria_ok"] and f["prioridad_ok"] for f in filas) / n, 1),
        "aciertos_ambas": sum(f["categoria_ok"] and f["prioridad_ok"] for f in filas),
        "limite_tokens_alcanzado": sum(f["limite_alcanzado"] for f in filas),
        "duracion_media_s": round(sum(f["duracion_s"] for f in filas) / n, 3),
        "duracion_mediana_s": round(median(f["duracion_s"] for f in filas), 3),
        "tokens_entrada_medios": round(sum(f["tokens_entrada"] for f in con_tokens) / len(con_tokens), 1) if con_tokens else None,
        "tokens_salida_medios": round(sum(f["tokens_salida"] for f in con_tokens) / len(con_tokens), 1) if con_tokens else None,
        "tokens_entrada_total": sum(f["tokens_entrada"] for f in con_tokens),
        "tokens_salida_total": sum(f["tokens_salida"] for f in con_tokens),
        "tokens_pensamiento_total": sum(f.get("tokens_pensamiento") or 0 for f in con_tokens),
        # Solo Claude tiene coste calculable con tarifa pública; Google no devuelve importe -> None.
        "coste_estimado_usd_total": round(sum(costes), 6) if costes and all(c is not None for c in costes) else None,
    }


def preparar(condicion):
    """Devuelve (modelo, función que construye los mensajes, función que llama al proveedor, info)."""
    if condicion == "claude_fewshot":
        version, ejemplos = cargar_fewshot()
        return (modelo_claude(), lambda inc: mensajes_fewshot(inc, ejemplos), claude.generar,
                {"proveedor": "Anthropic API", "fewshot_version": version, "fewshot_ids": [e["id"] for e in ejemplos]})
    modelo = modelo_gemini_base() if condicion == "gemini_base" else variable("GEMINI_TUNED_ENDPOINT")
    return (modelo, mensajes_basicos, gemini.generar,
            {"proveedor": "Google Cloud (Gemini Enterprise Agent Platform)", "thinking_level": GEMINI["thinking_level"]})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--condicion", choices=CONDICIONES, required=True)
    p.add_argument("--split", choices=["validacion", "test"], required=True)
    a = p.parse_args()

    verificar_datos()
    carpeta = CARPETA_RESULTADOS / a.split
    destino = carpeta / f"{a.condicion}.jsonl"
    if a.split == "test" and destino.exists():
        raise SystemExit(f"{destino.name} ya existe: el test se evalúa una sola vez y no se sobrescribe.")

    modelo, construir, llamar, info = preparar(a.condicion)
    print(f"Condición {a.condicion} | modelo {modelo} | split {a.split}")

    filas = []
    for caso in cargar_split(a.split):
        fila = {"id": caso["id"], "incidencia": caso["incidencia"],
                "esperado": {"categoria": caso["categoria"], "prioridad": caso["prioridad"]}}
        try:
            r = llamar(modelo, construir(caso["incidencia"]))
            error = None
        except Exception as e:  # noqa: BLE001 - cualquier fallo de la API se registra, sin reintentar
            r = {"salida": None, "duracion_s": 0.0, "tokens_entrada": None, "tokens_salida": None,
                 "motivo_parada": None}
            error = f"{type(e).__name__}: {str(e)[:300]}"

        valida, objeto, motivo = validar(r["salida"]) if r["salida"] is not None else (False, None, "error de la API")
        fila.update({
            "salida_original": r["salida"],
            "json_valido": valida,
            "motivo_validador": motivo,
            "categoria": objeto["categoria"] if valida else None,
            "prioridad": objeto["prioridad"] if valida else None,
            "categoria_ok": valida and objeto["categoria"] == caso["categoria"],
            "prioridad_ok": valida and objeto["prioridad"] == caso["prioridad"],
            "limite_alcanzado": str(r.get("motivo_parada")).upper() in ("MAX_TOKENS", "FINISHREASON.MAX_TOKENS"),
            "error_api": error,
            **{k: v for k, v in r.items() if k != "salida"},
        })
        filas.append(fila)
        marca = "API " if error else "OK  " if fila["categoria_ok"] and fila["prioridad_ok"] else "JSON" if not valida else "ERR "
        print(f"  [{marca}] {caso['id']} esperado {caso['categoria']}/{caso['prioridad']} -> "
              f"{fila['categoria']}/{fila['prioridad']} ({error or motivo}) {r['duracion_s']} s")

    carpeta.mkdir(parents=True, exist_ok=True)
    destino.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas), encoding="utf-8")
    resumen = {
        "condicion": a.condicion, "split": a.split, "modelo": modelo,
        "modelo_respuesta": next((f.get("modelo_respuesta") for f in filas if f.get("modelo_respuesta")), None),
        **info, "protocolo": PROTOCOLO,
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **metricas(filas),
    }
    (carpeta / f"{a.condicion}.resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False) + "\n",
                                                        encoding="utf-8")
    print(json.dumps({k: resumen[k] for k in ("condicion", "split", "errores_api", "json_valido_pct", "categoria_pct",
                                               "prioridad_pct", "ambas_pct", "duracion_mediana_s",
                                               "coste_estimado_usd_total")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
