# ============================================================
# PRIMERA PRUEBA: "Responde exactamente: API lista."
# Comprueba la integración (credenciales, proyecto, región y modelo), no la calidad.
#
#   python comprobar_conexion.py              -> Gemini base y Claude
#   python comprobar_conexion.py --ajustado   -> además, el endpoint del Gemini ajustado
# ============================================================

import argparse
import json

from practica8 import claude, gemini
from practica8.config import CARPETA_RESULTADOS, modelo_claude, modelo_gemini_base, variable

PRUEBA = [{"role": "system", "content": "Eres un asistente de pruebas."},
          {"role": "user", "content": "Responde exactamente: API lista."}]


def probar(nombre, llamar, modelo):
    try:
        r = llamar(modelo, PRUEBA)
        print(f"[OK]    {nombre}: {r['salida']!r} | {r['duracion_s']} s | tokens {r['tokens_entrada']}/{r['tokens_salida']} "
              f"| parada {r['motivo_parada']} | modelo {r['modelo_respuesta']}")
        return {"condicion": nombre, "ok": True, **r}
    except Exception as e:  # noqa: BLE001
        print(f"[ERROR] {nombre}: {type(e).__name__}: {str(e)[:400]}")
        return {"condicion": nombre, "ok": False, "error": f"{type(e).__name__}: {str(e)[:400]}"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ajustado", action="store_true")
    p.add_argument("--solo", choices=["gemini", "claude"])
    a = p.parse_args()

    resultados = []
    if a.solo != "claude":
        resultados.append(probar("gemini_base", gemini.generar, modelo_gemini_base()))
        if a.ajustado:
            resultados.append(probar("gemini_ajustado", gemini.generar, variable("GEMINI_TUNED_ENDPOINT")))
    if a.solo != "gemini":
        resultados.append(probar("claude", claude.generar, modelo_claude()))

    CARPETA_RESULTADOS.mkdir(exist_ok=True)
    (CARPETA_RESULTADOS / "conexion.json").write_text(json.dumps(resultados, indent=2, ensure_ascii=False) + "\n",
                                                      encoding="utf-8")


if __name__ == "__main__":
    main()
