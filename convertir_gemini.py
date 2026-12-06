# ============================================================
# CONVERSOR: datos de la práctica 7 -> JSONL de Gemini (supervised tuning)
#
# Cada línea:
#   {"systemInstruction": {"role": "system", "parts": [{"text": <instrucciones básicas>}]},
#    "contents": [{"role": "user",  "parts": [{"text": <incidencia>}]},
#                 {"role": "model", "parts": [{"text": <JSON objetivo>}]}]}
#
# - Mismas instrucciones básicas que Qwen (prompts/basico.txt) y mismo JSON objetivo que el LoRA.
# - El id original NO va dentro del JSONL: se guarda aparte en datos/gemini/ids.json
#   (línea n del archivo convertido <-> id de la práctica 7).
# - Train y validación se subirán a Google; el test se convierte solo para comprobarlo y
#   NUNCA se sube ni se usa para entrenar o elegir ejemplos.
#
# Ejecutar:  python convertir_gemini.py
# ============================================================

import json

from practica8.config import CARPETA_GEMINI, cargar_split, sha256, verificar_datos
from practica8.prompts import INSTRUCCIONES_BASICAS, respuesta_esperada

SPLITS = ("train", "validacion", "test")


def a_gemini(ejemplo):
    return {
        "systemInstruction": {"role": "system", "parts": [{"text": INSTRUCCIONES_BASICAS}]},
        "contents": [
            {"role": "user", "parts": [{"text": ejemplo["incidencia"]}]},
            {"role": "model", "parts": [{"text": respuesta_esperada(ejemplo)}]},
        ],
    }


def comprobar_separacion(grupos):
    """El test no puede aparecer en train/validación (ni por id ni por texto)."""
    test_ids = {e["id"] for e in grupos["test"]}
    test_textos = {e["incidencia"] for e in grupos["test"]}
    for nombre in ("train", "validacion"):
        if test_ids & {e["id"] for e in grupos[nombre]} or test_textos & {e["incidencia"] for e in grupos[nombre]}:
            raise SystemExit(f"Hay ejemplos del test en {nombre}")


def main():
    hashes_originales = verificar_datos()
    grupos = {nombre: cargar_split(nombre) for nombre in SPLITS}
    comprobar_separacion(grupos)

    CARPETA_GEMINI.mkdir(parents=True, exist_ok=True)
    relacion = {"_descripcion": "Línea n (empezando en 1) de datos/gemini/<split>.jsonl <-> id original de la práctica 7"}
    for nombre, ejemplos in grupos.items():
        ruta = CARPETA_GEMINI / f"{nombre}.jsonl"
        with ruta.open("w", encoding="utf-8", newline="\n") as f:
            for ejemplo in ejemplos:
                f.write(json.dumps(a_gemini(ejemplo), ensure_ascii=False) + "\n")
        relacion[nombre] = {
            "archivo": f"datos/gemini/{nombre}.jsonl",
            "lineas": len(ejemplos),
            "sha256_original": hashes_originales[nombre],
            "sha256_convertido": sha256(ruta),
            "se_sube_a_google": nombre != "test",
            "ids_por_linea": [e["id"] for e in ejemplos],
        }
        print(f"{nombre:10s} {len(ejemplos):3d} ejemplos -> {ruta.relative_to(CARPETA_GEMINI.parent.parent)}")

    (CARPETA_GEMINI / "ids.json").write_text(json.dumps(relacion, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8", newline="\n")
    print("Relación de ids guardada en datos/gemini/ids.json. No se ha subido nada a Google.")


if __name__ == "__main__":
    main()
