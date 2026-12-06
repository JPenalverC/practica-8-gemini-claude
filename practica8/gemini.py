# ============================================================
# GEMINI EN GOOGLE CLOUD (Gemini Enterprise Agent Platform / Vertex AI)
#
# - Autenticación con ADC (gcloud auth application-default login): sin claves en el código.
# - Misma configuración para el modelo base y el ajustado:
#   temperatura 0, 160 tokens de salida y thinking level MINIMAL.
# - Sin JSON mode (response_mime_type/response_schema), sin herramientas y sin reintentos.
# ============================================================

import time

from practica8.config import GEMINI, PROTOCOLO, proyecto, region_inferencia

# Región del trabajo de tuning -> multirregión donde se sirve el modelo (base y ajustado).
MULTIRREGION = {"europe-west4": "eu", "us-central1": "us"}


def cliente(ubicacion):
    from google import genai
    from google.genai import types

    return genai.Client(
        vertexai=True,
        project=proyecto(),
        location=ubicacion,
        # Sin reintentos automáticos: un fallo se registra como error.
        http_options=types.HttpOptions(api_version="v1", timeout=60_000,
                                       retry_options=types.HttpRetryOptions(attempts=1)),
    )


def recurso_inferencia(modelo):
    """Devuelve (ubicación, modelo) para generate_content.

    - Modelo publicado (p. ej. gemini-3.1-flash-lite): se usa la multirregión de .env.
    - Endpoint ajustado (projects/.../locations/europe-west4/endpoints/ID): se consulta en la
      multirregión correspondiente (eu), conservando su ID, como indica la documentación de tuning.
    """
    if not modelo.startswith("projects/"):
        return region_inferencia(), modelo
    partes = modelo.split("/")
    i = partes.index("locations") + 1
    partes[i] = MULTIRREGION.get(partes[i], partes[i])
    return partes[i], "/".join(partes)


def configuracion(instrucciones):
    from google.genai import types

    return types.GenerateContentConfig(
        system_instruction=instrucciones,
        temperature=PROTOCOLO["temperatura"],
        max_output_tokens=PROTOCOLO["max_tokens_salida"],
        thinking_config=types.ThinkingConfig(thinking_level=GEMINI["thinking_level"]),
    )


def contenidos(mensajes):
    """Mensajes neutros -> contents/parts de Gemini (assistant se llama model)."""
    from google.genai import types

    return [
        types.Content(role="model" if m["role"] == "assistant" else "user", parts=[types.Part(text=m["content"])])
        for m in mensajes if m["role"] != "system"
    ]


def generar(modelo, mensajes, cliente_gemini=None):
    """Una llamada a generate_content. Devuelve la respuesta ORIGINAL y el consumo informado."""
    ubicacion, recurso = recurso_inferencia(modelo)
    propio = cliente_gemini is None
    cliente_gemini = cliente_gemini or cliente(ubicacion)
    try:
        inicio = time.perf_counter()
        r = cliente_gemini.models.generate_content(
            model=recurso, contents=contenidos(mensajes), config=configuracion(mensajes[0]["content"]))
        duracion = time.perf_counter() - inicio
    finally:
        if propio:
            cliente_gemini.close()

    candidato = r.candidates[0] if r.candidates else None
    partes = (candidato.content.parts or []) if candidato and candidato.content else []
    uso = r.usage_metadata
    return {
        # Solo texto de respuesta; los bloques marcados como pensamiento no son respuesta.
        "salida": "".join(p.text or "" for p in partes if not p.thought),
        "duracion_s": round(duracion, 3),
        "tokens_entrada": uso.prompt_token_count if uso else None,
        "tokens_salida": uso.candidates_token_count if uso else None,
        "tokens_pensamiento": (uso.thoughts_token_count or 0) if uso else None,
        "motivo_parada": str(candidato.finish_reason.value) if candidato and candidato.finish_reason else None,
        "modelo_respuesta": r.model_version,
        "id_respuesta": r.response_id,
        "recurso": recurso,
        "ubicacion": ubicacion,
    }
