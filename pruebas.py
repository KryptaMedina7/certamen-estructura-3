import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from archivos import cargar_datos, guardar_registros


class PruebasArchivos(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)

        self.carpeta = Path(temporal.name) / "datos"

    def test_primer_inicio(self) -> None:
        datos = cargar_datos(self.carpeta)
        nombres = ["Concepción", "Chillán", "Linares", "Talca", "Rancagua", "Santiago"]
        ciudades = datos["ciudades"]

        self.assertEqual([ciudad["nombre"] for ciudad in ciudades], nombres)
        self.assertEqual([ciudad["posicion"] for ciudad in ciudades], list(range(6)))
        self.assertEqual(len({ciudad["id_ciudad"] for ciudad in ciudades}), 6)

        for entidad in ("ciudades", "clientes", "buses", "viajes", "pasajes"):
            self.assertTrue((self.carpeta / f"{entidad}.json").is_file())

        self.assertEqual(datos["pasajes"], [])

    def test_reinicio_lee_los_archivos_existentes(self) -> None:
        datos = cargar_datos(self.carpeta)
        ciudades = datos["ciudades"]
        ruta = self.carpeta / "ciudades.json"

        # Si al reiniciar sigue el ID 20, sabemos que se leyó el archivo guardado.
        ciudades[0]["id_ciudad"] = 20
        guardar_registros(ruta, ciudades[::-1])
        antes = ruta.read_bytes()

        al_reiniciar = cargar_datos(self.carpeta)

        self.assertEqual(al_reiniciar["ciudades"], ciudades)
        self.assertEqual(ruta.read_bytes(), antes)

    def test_archivos_vacios(self) -> None:
        self.carpeta.mkdir()
        (self.carpeta / "buses.json").write_text("", encoding="utf-8")
        (self.carpeta / "ciudades.json").write_text("[]", encoding="utf-8")

        datos = cargar_datos(self.carpeta)

        self.assertEqual(datos["buses"], [])
        self.assertEqual(len(datos["ciudades"]), 6)
        self.assertEqual(cargar_datos(self.carpeta), datos)

    def test_archivo_danado_se_conserva(self) -> None:
        cargar_datos(self.carpeta)
        ruta = self.carpeta / "clientes.json"

        for contenido in ("[{", "{}", "null", "[3]"):
            with self.subTest(contenido=contenido):
                ruta.write_text(contenido, encoding="utf-8")

                with self.assertRaisesRegex(ValueError, "clientes.json"):
                    cargar_datos(self.carpeta)

                self.assertEqual(ruta.read_text(encoding="utf-8"), contenido)

    def test_catalogo_con_posicion_repetida(self) -> None:
        ciudades = cargar_datos(self.carpeta)["ciudades"]
        ciudades[-1]["posicion"] = 0
        ruta = self.carpeta / "ciudades.json"

        guardar_registros(ruta, ciudades)
        antes = ruta.read_bytes()

        with self.assertRaisesRegex(ValueError, "posición"):
            cargar_datos(self.carpeta)

        self.assertEqual(ruta.read_bytes(), antes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
