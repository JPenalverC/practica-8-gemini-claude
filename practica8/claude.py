# ============================================================
# CLAUDE (API de Anthropic, Messages API) - referencia SIN ajustar
#
# - Clave en ANTHROPIC_API_KEY (.env); nunca se imprime.
# - Temperatura 0 y 160 tokens de salida, como el resto de condiciones.
#   El SDK 1.x usa la versión de API 2023-06-01, que admite temperature;
#   se envía con extra_body porque el SDK 1.x ya no la declara como argumento.
# - Sin thinking, sin JSON mode / structured outputs, sin herramientas y sin reintentos.
# ============================================================

import time

from practica8.config import PROTOCOLO, TARIFAS


def cliente():
    import anthropic

    return anthropic.Anthropic(max_retries=0, timeout=60.0)


def coste_estimado(modelo, tokens_entrada, tokens_salida):
    """Coste a partir de los tokens que devuelve la API y la tarifa pública. No es una factura."""
    tarifa = TARIFAS.get(modelo)
    if not tarifa or tokens_entrada is None or tokens_salida is None:
        return None
    return round((tokens_entrada * tarifa["entrada"] + tokens_salida * tarifa["salida"]) / 1_000_000, 6)


def generar(modelo, mensajes, cliente_claude=None):
    propio = cliente_claude is None
    cliente_claude = cliente_claude or cliente()
    try:
        inicio = time.perf_counter()
        r = cliente_claude.messages.create(
            model=modelo,
            max_tokens=PROTOCOLO["max_tokens_salida"],
            system=mensajes[0]["content"],
            messages=[{"role": m["role"], "content": m["content"]} for m in mensajes[1:]],
            extra_body={"temperature": PROTOCOLO["temperatura"]},
        )
        duracion = time.perf_counter() - inicio
    finally:
        if propio:
            cliente_claude.close()

    return {
        "salida": "".join(b.text for b in r.content if b.type == "text"),
        "duracion_s": round(duracion, 3),
        "tokens_entrada": r.usage.input_tokens,
        "tokens_salida": r.usage.output_tokens,
        "tokens_pensamiento": 0,
        "motivo_parada": r.stop_reason,
        "modelo_respuesta": r.model,
        "id_respuesta": r.id,
        "id_peticion": r._request_id,
        "coste_estimado_usd": coste_estimado(modelo, r.usage.input_tokens, r.usage.output_tokens),
    }
