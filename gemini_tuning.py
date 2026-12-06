# ============================================================
# FINE-TUNING REAL DE GEMINI (ajuste supervisado gestionado en Google Cloud)
#
#   python gemini_tuning.py preparar   -> muestra la especificación (no llama a Google)
#   python gemini_tuning.py estimar    -> cuenta tokens del train con la API (gratis) y estima el coste
#   python gemini_tuning.py subir      -> sube train y validación al bucket (el test NO se sube)
#   python gemini_tuning.py crear      -> crea el trabajo de tuning (CUESTA DINERO, una sola vez)
#   python gemini_tuning.py estado     -> consulta el trabajo y guarda el estado final y el endpoint
#
# Evidencias en resultados/gemini_tuning/ (recibo del trabajo, estado final, estimación).
# Proyecto, bucket, regiones y modelo se leen de .env.
# ============================================================

import argparse
import json
from datetime import datetime, timezone

from practica8.config import (CARPETA_GEMINI, CARPETA_RESULTADOS, GEMINI, bucket, cargar_jsonl,
                              modelo_gemini_base, proyecto, region_inferencia, region_tuning, sha256,
                              variable, verificar_datos)

CARPETA = CARPETA_RESULTADOS / "gemini_tuning"
RECIBO = CARPETA / "trabajo.json"
ESTADO_FINAL = CARPETA / "estado_final.json"
TUNING = GEMINI["tuning"]


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def guardar(ruta, datos):
    CARPETA.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def especificacion():
    prefijo = TUNING["prefijo_bucket"]
    return {
        "proyecto": proyecto(),
        "region_tuning": region_tuning(),
        "region_inferencia": region_inferencia(),
        "modelo_base": modelo_gemini_base(),
        "train_uri": f"gs://{bucket()}/{prefijo}/train.jsonl",
        "validacion_uri": f"gs://{bucket()}/{prefijo}/validacion.jsonl",
        "epocas": TUNING["epocas"],
        "adapter_size": TUNING["adapter_size"],
        "nombre_modelo_ajustado": TUNING["nombre_modelo_ajustado"],
    }


def config_sdk(spec):
    from google.genai import types

    tamanos = {1: "ADAPTER_SIZE_ONE", 2: "ADAPTER_SIZE_TWO", 4: "ADAPTER_SIZE_FOUR", 8: "ADAPTER_SIZE_EIGHT",
               16: "ADAPTER_SIZE_SIXTEEN", 32: "ADAPTER_SIZE_THIRTY_TWO"}
    return types.CreateTuningJobConfig(
        tuned_model_display_name=spec["nombre_modelo_ajustado"],
        epoch_count=spec["epocas"],
        adapter_size=types.AdapterSize[tamanos[spec["adapter_size"]]],
        validation_dataset=types.TuningValidationDataset(gcs_uri=spec["validacion_uri"]),
    )


def comprobar_conversion():
    """Los JSONL convertidos deben corresponder a los datos actuales (ids.json)."""
    relacion = json.loads((CARPETA_GEMINI / "ids.json").read_text(encoding="utf-8"))
    for nombre in ("train", "validacion"):
        if sha256(CARPETA_GEMINI / f"{nombre}.jsonl") != relacion[nombre]["sha256_convertido"]:
            raise SystemExit(f"datos/gemini/{nombre}.jsonl no coincide con ids.json: vuelve a ejecutar convertir_gemini.py")
    return relacion


def preparar():
    verificar_datos()
    comprobar_conversion()
    spec = especificacion()
    print(json.dumps({"especificacion": spec,
                      "config_sdk": config_sdk(spec).model_dump(mode="json", exclude_none=True),
                      "estado": "PREPARADO; no se ha llamado a Google"}, indent=2, ensure_ascii=False))


def estimar(precio_usd_millon):
    """Cuenta los tokens de cada ejemplo del train con count_tokens (no genera texto ni cobra)."""
    from practica8.gemini import cliente

    filas = cargar_jsonl(CARPETA_GEMINI / "train.jsonl")
    c = cliente(region_inferencia())
    try:
        sistema = filas[0]["systemInstruction"]["parts"][0]["text"]
        tokens_sistema = c.models.count_tokens(model=modelo_gemini_base(), contents=sistema).total_tokens
        textos = "\n".join(p["text"] for f in filas for m in f["contents"] for p in m["parts"])
        tokens_textos = c.models.count_tokens(model=modelo_gemini_base(), contents=textos).total_tokens
    finally:
        c.close()
    por_epoca = tokens_sistema * len(filas) + tokens_textos
    total = por_epoca * TUNING["epocas"]
    estimacion = {
        "fecha": ahora(),
        "ejemplos_train": len(filas),
        "tokens_instrucciones_por_ejemplo": tokens_sistema,
        "tokens_incidencias_y_respuestas": tokens_textos,
        "tokens_por_epoca_aprox": por_epoca,
        "epocas": TUNING["epocas"],
        "tokens_entrenamiento_aprox": total,
        "precio_usd_por_millon_tokens_entrenamiento": precio_usd_millon,
        "coste_estimado_usd": round(total * precio_usd_millon / 1_000_000, 4) if precio_usd_millon else None,
        "nota": "Estimación orientativa con count_tokens; el importe real se consulta en la facturación de Google Cloud.",
    }
    guardar(CARPETA / "estimacion.json", estimacion)
    print(json.dumps(estimacion, indent=2, ensure_ascii=False))


def subir():
    from google.cloud import storage

    comprobar_conversion()
    spec = especificacion()
    cliente = storage.Client(project=spec["proyecto"])
    try:
        b = cliente.bucket(bucket())
        for nombre, uri in (("train", spec["train_uri"]), ("validacion", spec["validacion_uri"])):
            blob = b.blob(uri.split("/", 3)[3])
            # if_generation_match=0: no sobrescribe un objeto que ya exista (evidencia intacta).
            blob.upload_from_filename(CARPETA_GEMINI / f"{nombre}.jsonl", content_type="application/jsonl",
                                      if_generation_match=0)
            print(f"Subido {nombre}: {uri}")
    finally:
        cliente.close()
    print("El test NO se ha subido.")


def crear():
    from google.genai import types
    from practica8.gemini import cliente

    if RECIBO.exists():
        raise SystemExit(f"Ya existe {RECIBO.name}: hay un trabajo creado. Consulta su estado; no se crea otro.")
    verificar_datos()
    comprobar_conversion()
    spec = especificacion()
    c = cliente(spec["region_tuning"])
    try:
        trabajo = c.tunings.tune(
            base_model=spec["modelo_base"],
            training_dataset=types.TuningDataset(gcs_uri=spec["train_uri"]),
            config=config_sdk(spec),
        )
    finally:
        c.close()
    guardar(RECIBO, {"fecha_creacion": ahora(), "especificacion": spec,
                     "respuesta_google": trabajo.model_dump(mode="json", exclude_none=True)})
    print(json.dumps({"trabajo": trabajo.name, "estado": str(trabajo.state)}, ensure_ascii=False))
    print(f"\nGuarda en .env:  GEMINI_TUNING_JOB={trabajo.name}")


def estado():
    from practica8.gemini import cliente

    nombre = variable("GEMINI_TUNING_JOB")
    c = cliente(region_tuning())
    try:
        trabajo = c.tunings.get(name=nombre)
    finally:
        c.close()
    datos = trabajo.model_dump(mode="json", exclude_none=True)
    estado_txt = str(trabajo.state.value if trabajo.state else None)
    print(f"Trabajo: {trabajo.name}\nEstado:  {estado_txt}")
    if trabajo.state and trabajo.state.value == "JOB_STATE_SUCCEEDED":
        guardar(ESTADO_FINAL, {"fecha_consulta": ahora(), **datos})
        print(f"Modelo ajustado: {trabajo.tuned_model.model}")
        print(f"Endpoint:        {trabajo.tuned_model.endpoint}")
        print(f"\nGuarda en .env:  GEMINI_TUNED_ENDPOINT={trabajo.tuned_model.endpoint}")
        print(f"Estado final guardado en {ESTADO_FINAL.relative_to(CARPETA_RESULTADOS.parent)}")
    elif trabajo.error:
        guardar(CARPETA / "estado_error.json", {"fecha_consulta": ahora(), **datos})
        print(f"Error: {trabajo.error}")


def main():
    p = argparse.ArgumentParser(description="Fine-tuning de Gemini en Google Cloud")
    p.add_argument("accion", choices=["preparar", "estimar", "subir", "crear", "estado"])
    p.add_argument("--precio", type=float, help="USD por millón de tokens de entrenamiento (para estimar)")
    p.add_argument("--si", action="store_true", help="No pedir confirmación al crear")
    a = p.parse_args()
    if a.accion == "crear" and not a.si and input(
            "Esto crea un trabajo de tuning de pago en Google Cloud. Escribe SI para continuar: ").strip() != "SI":
        raise SystemExit("Cancelado.")
    {"preparar": preparar, "estimar": lambda: estimar(a.precio), "subir": subir, "crear": crear,
     "estado": estado}[a.accion]()


if __name__ == "__main__":
    main()
