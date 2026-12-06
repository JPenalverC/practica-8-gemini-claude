# ============================================================
# CONFIGURACIÓN COMÚN
# Proyecto, ubicaciones y modelos se leen de variables de entorno (.env).
# El resto de parámetros está fijado en config/experimento.json.
# ============================================================

import hashlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Acentos correctos en cualquier terminal de Windows.
sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

EXPERIMENTO = json.loads((RAIZ / "config" / "experimento.json").read_text(encoding="utf-8"))
PROTOCOLO = EXPERIMENTO["protocolo"]
GEMINI = EXPERIMENTO["gemini"]
CLAUDE = EXPERIMENTO["claude"]
TARIFAS = EXPERIMENTO["tarifas_usd_por_millon"]

CARPETA_DATOS = RAIZ / "datos"
CARPETA_GEMINI = CARPETA_DATOS / "gemini"
CARPETA_RESULTADOS = RAIZ / "resultados"


def variable(nombre, defecto=None):
    """Lee una variable de entorno obligatoria. Nunca imprime su valor."""
    valor = os.getenv(nombre) or defecto
    if not valor:
        raise SystemExit(f"Falta la variable {nombre} en .env (ver .env.example)")
    return valor


def proyecto():
    return variable("GOOGLE_CLOUD_PROJECT")


def region_tuning():
    return variable("GEMINI_TUNING_LOCATION", "europe-west4")


def region_inferencia():
    return variable("GEMINI_SERVING_LOCATION", "eu")


def modelo_gemini_base():
    return variable("GEMINI_BASE_MODEL", "gemini-3.1-flash-lite")


def modelo_claude():
    return variable("CLAUDE_MODEL", "claude-haiku-4-5")


def bucket():
    return variable("TUNING_BUCKET").removeprefix("gs://").strip("/")


# ------------------------------------------------------------
# Datos de la práctica 7 (sin cambios) y comprobación de integridad
# ------------------------------------------------------------

def cargar_jsonl(ruta):
    return [json.loads(linea) for linea in Path(ruta).read_text(encoding="utf-8").splitlines() if linea.strip()]


def cargar_split(nombre):
    return cargar_jsonl(CARPETA_DATOS / f"{nombre}.jsonl")


def sha256(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def verificar_datos():
    """Comprueba que los datos son exactamente los de la práctica 7 (SHA-256 del manifiesto)."""
    manifiesto = json.loads((CARPETA_DATOS / "manifiesto.json").read_text(encoding="utf-8"))
    for nombre, grupo in manifiesto["grupos"].items():
        real = sha256(CARPETA_DATOS / grupo["archivo"])
        if real != grupo["sha256"]:
            raise SystemExit(f"Los datos de {nombre} han cambiado respecto a la práctica 7 (SHA-256 distinto)")
    return {nombre: grupo["sha256"] for nombre, grupo in manifiesto["grupos"].items()}
