# ============================================================
# MENSAJES PARA LOS MODELOS (mismos prompts que la práctica 7)
#   - basicos : instrucciones básicas + incidencia (Gemini base y Gemini ajustado)
#   - fewshot : instrucciones básicas + 12 ejemplos del TRAIN + incidencia (Claude)
# Formato neutro: [{"role": "system"|"user"|"assistant", "content": texto}]
# Cada proveedor lo traduce a su API (gemini.py y claude.py).
# ============================================================

import json

from practica8.config import CLAUDE, RAIZ, cargar_split
from practica8.esquema import a_json

INSTRUCCIONES_BASICAS = (RAIZ / "prompts" / "basico.txt").read_text(encoding="utf-8").strip()


def respuesta_esperada(ejemplo):
    """JSON objetivo, idéntico al que aprendió el LoRA de Qwen."""
    return a_json(ejemplo["categoria"], ejemplo["prioridad"], ejemplo["respuesta"])


def mensajes_basicos(incidencia):
    return [
        {"role": "system", "content": INSTRUCCIONES_BASICAS},
        {"role": "user", "content": incidencia},
    ]


def cargar_fewshot(version=None):
    """Ejemplos few-shot de la versión congelada en la práctica 7. Todos salen del train."""
    config = json.loads((RAIZ / "prompts" / "fewshot.json").read_text(encoding="utf-8"))
    version = version or CLAUDE["fewshot_version"]
    ids = config["versiones"][version]["ids"]
    train = {e["id"]: e for e in cargar_split("train")}
    faltan = [i for i in ids if i not in train]
    if faltan:
        raise ValueError(f"Los ejemplos few-shot deben salir del entrenamiento: {faltan}")
    return version, [train[i] for i in ids]


def mensajes_fewshot(incidencia, ejemplos):
    mensajes = [{"role": "system", "content": INSTRUCCIONES_BASICAS}]
    for ejemplo in ejemplos:
        mensajes.append({"role": "user", "content": ejemplo["incidencia"]})
        mensajes.append({"role": "assistant", "content": respuesta_esperada(ejemplo)})
    mensajes.append({"role": "user", "content": incidencia})
    return mensajes
