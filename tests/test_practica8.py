# Pruebas offline: no llaman a Google ni a Anthropic.
#   python -m unittest discover -s tests -v

import json
import unittest

from evaluar import metricas
from practica8.claude import coste_estimado
from practica8.config import CARPETA_GEMINI, RAIZ, cargar_jsonl, cargar_split, sha256, verificar_datos
from practica8.esquema import validar
from practica8.gemini import contenidos, recurso_inferencia
from practica8.prompts import INSTRUCCIONES_BASICAS, cargar_fewshot, mensajes_fewshot

# SHA-256 de practica7/esquema.py: el validador es exactamente el de la práctica 7.
SHA_VALIDADOR_P7 = "8b0559319f9d45d1ec20d1c36c8e55da747a0eec9090bc395cdccb09f81c4af5"


class TestDatos(unittest.TestCase):
    def test_datos_identicos_a_la_practica_7(self):
        verificar_datos()  # lanza SystemExit si algún SHA-256 no coincide

    def test_test_separado_de_train_y_validacion(self):
        test = cargar_split("test")
        for nombre in ("train", "validacion"):
            otros = cargar_split(nombre)
            self.assertFalse({e["id"] for e in test} & {e["id"] for e in otros})
            self.assertFalse({e["incidencia"] for e in test} & {e["incidencia"] for e in otros})


class TestConversor(unittest.TestCase):
    def test_formato_y_relacion_de_ids(self):
        relacion = json.loads((CARPETA_GEMINI / "ids.json").read_text(encoding="utf-8"))
        for nombre, n in (("train", 240), ("validacion", 30), ("test", 30)):
            originales = cargar_split(nombre)
            convertidos = cargar_jsonl(CARPETA_GEMINI / f"{nombre}.jsonl")
            self.assertEqual(len(convertidos), n)
            self.assertEqual(relacion[nombre]["ids_por_linea"], [e["id"] for e in originales])
            self.assertEqual(relacion[nombre]["sha256_convertido"], sha256(CARPETA_GEMINI / f"{nombre}.jsonl"))
            for original, fila in zip(originales, convertidos):
                self.assertEqual(set(fila), {"systemInstruction", "contents"})
                self.assertEqual(fila["systemInstruction"]["parts"][0]["text"], INSTRUCCIONES_BASICAS)
                usuario, modelo = fila["contents"]
                self.assertEqual((usuario["role"], modelo["role"]), ("user", "model"))
                self.assertEqual(usuario["parts"][0]["text"], original["incidencia"])
                valida, obj, _ = validar(modelo["parts"][0]["text"])
                self.assertTrue(valida)
                self.assertEqual((obj["categoria"], obj["prioridad"]), (original["categoria"], original["prioridad"]))

    def test_el_test_no_se_sube(self):
        relacion = json.loads((CARPETA_GEMINI / "ids.json").read_text(encoding="utf-8"))
        self.assertFalse(relacion["test"]["se_sube_a_google"])


class TestPrompts(unittest.TestCase):
    def test_fewshot_de_claude_es_la_v2_congelada_y_sale_del_train(self):
        version, ejemplos = cargar_fewshot()
        self.assertEqual(version, "v2")
        self.assertEqual(len(ejemplos), 12)
        train_ids = {e["id"] for e in cargar_split("train")}
        self.assertTrue(all(e["id"] in train_ids for e in ejemplos))
        mensajes = mensajes_fewshot("prueba", ejemplos)
        self.assertEqual(len(mensajes), 1 + 2 * 12 + 1)
        self.assertEqual(mensajes[-1], {"role": "user", "content": "prueba"})

    def test_validador_identico_a_la_practica_7(self):
        self.assertEqual(sha256(RAIZ / "practica8" / "esquema.py"), SHA_VALIDADOR_P7)


class TestProveedores(unittest.TestCase):
    def test_endpoint_ajustado_se_consulta_en_la_multirregion(self):
        self.assertEqual(recurso_inferencia("projects/1/locations/europe-west4/endpoints/9"),
                         ("eu", "projects/1/locations/eu/endpoints/9"))
        self.assertEqual(recurso_inferencia("projects/1/locations/us-central1/endpoints/9")[0], "us")

    def test_contenidos_gemini_sin_system_y_con_rol_model(self):
        c = contenidos([{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                        {"role": "assistant", "content": "a"}, {"role": "user", "content": "v"}])
        self.assertEqual([x.role for x in c], ["user", "model", "user"])

    def test_coste_claude_por_tarifa(self):
        self.assertAlmostEqual(coste_estimado("claude-haiku-4-5", 1_000_000, 100_000), 1.5)
        self.assertIsNone(coste_estimado("modelo-desconocido", 10, 10))

    def test_un_error_de_api_cuenta_como_fallo(self):
        ok = {"json_valido": True, "categoria_ok": True, "prioridad_ok": True, "limite_alcanzado": False,
              "duracion_s": 1.0, "tokens_entrada": 10, "tokens_salida": 5, "error_api": None}
        fallo = {"json_valido": False, "categoria_ok": False, "prioridad_ok": False, "limite_alcanzado": False,
                 "duracion_s": 0.0, "tokens_entrada": None, "tokens_salida": None, "error_api": "HTTP 429"}
        m = metricas([ok, fallo])
        self.assertEqual((m["casos"], m["ambas_pct"], m["errores_api"]), (2, 50.0, 1))


if __name__ == "__main__":
    unittest.main()
