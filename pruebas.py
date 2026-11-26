import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from algoritmos import ordenar_nomina_burbuja, texto_alfabetico
from archivos import cargar_datos, ciudades_iniciales, guardar_registros, leer_registros
from gestion import buscar_bus, leer_buses, registrar_bus
from gestion import buscar_cliente, leer_clientes, registrar_cliente
from main import mostrar_listado_clientes
from pasajes import anular_pasaje, disponibilidad_por_tramo, nomina_por_viaje, reporte_por_viaje, vender_pasaje
from viajes import calcular_tarifa, cargar_agenda, programar_viaje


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


class PruebasClientes(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.ruta = Path(temporal.name) / "clientes.json"
        self.datos = {
            "rut": "10.000.013-k",
            "nombres": "  Ana   Sofía ",
            "apellido_paterno": "Del Río",
            "apellido_materno": "Pérez",
            "contacto": "ana@example.test",
        }

    def test_registrar_y_buscar(self) -> None:
        cliente = registrar_cliente(self.datos, self.ruta)

        self.assertEqual(cliente["id_cliente"], 1)
        self.assertEqual(cliente["rut"], "10000013-K")
        self.assertEqual(cliente["nombres"], "Ana Sofía")
        self.assertEqual(buscar_cliente("rut", "10000013k", self.ruta), cliente)
        self.assertEqual(buscar_cliente("id_cliente", "1", self.ruta), cliente)
        self.assertIsNone(buscar_cliente("rut", "10.000.004-0", self.ruta))
        self.assertIsNone(buscar_cliente("id_cliente", "2", self.ruta))

    def test_rut_repetido_con_otro_formato(self) -> None:
        registrar_cliente(self.datos, self.ruta)
        antes = self.ruta.read_bytes()

        for rut in ("10000013-k", "10000013K", "10.000.013-K"):
            with self.subTest(rut=rut), self.assertRaisesRegex(ValueError, "registrado"):
                registrar_cliente({**self.datos, "rut": rut}, self.ruta)

        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_listado_sin_clientes(self) -> None:
        guardar_registros(self.ruta, [])
        salida = StringIO()

        with redirect_stdout(salida):
            mostrar_listado_clientes(leer_clientes(self.ruta))

        self.assertIn("Todavía no hay clientes registrados.", salida.getvalue())
        self.assertNotIn("ID:", salida.getvalue())

    def test_listado_con_varios_clientes(self) -> None:
        registrar_cliente(self.datos, self.ruta)
        otra_persona = {**self.datos, "rut": "10.000.004-0", "contacto": "otra@example.test"}
        registrar_cliente(otra_persona, self.ruta)

        antes = self.ruta.read_bytes()
        salida = StringIO()

        with redirect_stdout(salida):
            mostrar_listado_clientes(leer_clientes(self.ruta))

        # Dos personas pueden tener el mismo nombre y ambas deben aparecer.
        filas = [
            linea for linea in salida.getvalue().splitlines()
            if linea.startswith(("ID:", "Nombre:", "Contacto:"))
        ]
        self.assertEqual(filas, [
            "ID: 1   RUT: 10000013-K",
            "Nombre: Ana Sofía Del Río Pérez",
            "Contacto: ana@example.test",
            "ID: 2   RUT: 10000004-0",
            "Nombre: Ana Sofía Del Río Pérez",
            "Contacto: otra@example.test",
        ])
        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_rechazar_campos_vacios_y_rut_invalido(self) -> None:
        for campo in self.datos:
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                registrar_cliente({**self.datos, campo: "  "}, self.ruta)

        for rut in ("10.000.013-5", "0-0", "10..000.013-K", "abc"):
            with self.subTest(rut=rut), self.assertRaises(ValueError):
                registrar_cliente({**self.datos, "rut": rut}, self.ruta)

        self.assertFalse(self.ruta.exists())

    def test_siguiente_id_con_registros_anteriores(self) -> None:
        # El siguiente ID debe salir del mayor guardado aunque haya saltos.
        guardar_registros(self.ruta, [{**self.datos, "id_cliente": 9}])
        nuevo = registrar_cliente({**self.datos, "rut": "10.000.004-0"}, self.ruta)

        self.assertEqual(nuevo["id_cliente"], 10)
        self.assertEqual(buscar_cliente("rut", "10000004-0", self.ruta), nuevo)
        self.assertEqual(buscar_cliente("rut", "10000013K", self.ruta)["id_cliente"], 9)

    def test_consultas_invalidas(self) -> None:
        for consulta in ("0", "-1", "1.5", "abc", ""):
            with self.subTest(consulta=consulta), self.assertRaisesRegex(ValueError, "ID"):
                buscar_cliente("id_cliente", consulta, self.ruta)

        with self.assertRaisesRegex(ValueError, "verificador"):
            buscar_cliente("rut", "10.000.013-5", self.ruta)

    def test_registro_incompleto_se_conserva(self) -> None:
        guardar_registros(self.ruta, [{"id_cliente": 1}])
        antes = self.ruta.read_bytes()

        with self.assertRaisesRegex(ValueError, "clientes.json"):
            registrar_cliente(self.datos, self.ruta)

        self.assertEqual(self.ruta.read_bytes(), antes)


class PruebasBuses(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.ruta = Path(temporal.name) / "buses.json"
        self.datos = {"patente": " ab-cd 12 ", "capacidad": "12", "estado": "disponible"}

    def test_listar_y_consultar_buses(self) -> None:
        guardar_registros(self.ruta, [])
        self.assertEqual(leer_buses(self.ruta), [])

        registrar_bus(self.datos, self.ruta)
        registrar_bus({"patente": "ef3456", "capacidad": 40, "estado": "NO DISPONIBLE"}, self.ruta)

        esperados = [
            {"id_bus": 1, "patente": "ABCD12", "capacidad": 12, "estado": "disponible"},
            {"id_bus": 2, "patente": "EF3456", "capacidad": 40, "estado": "no_disponible"},
        ]
        antes = self.ruta.read_bytes()
        self.assertEqual(leer_buses(self.ruta), esperados)
        self.assertEqual(buscar_bus("2", self.ruta), esperados[1])
        self.assertIsNone(buscar_bus("3", self.ruta))
        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_patente_repetida(self) -> None:
        registrar_bus(self.datos, self.ruta)
        antes = self.ruta.read_bytes()

        for patente in ("abcd12", "ABCD-12", "AB CD 12"):
            with self.subTest(patente=patente), self.assertRaisesRegex(ValueError, "patente"):
                registrar_bus({**self.datos, "patente": patente}, self.ruta)

        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_datos_invalidos(self) -> None:
        guardar_registros(self.ruta, [])
        antes = self.ruta.read_bytes()

        casos = {
            "capacidad": (0, -1, 3.5, True, "1.5", "", "diez"),
            "estado": ("", "ocupado", None),
            "patente": ("", " - ", "AB/1234"),
        }
        for campo, valores in casos.items():
            for valor in valores:
                with self.subTest(campo=campo, valor=valor), self.assertRaises(ValueError):
                    registrar_bus({**self.datos, campo: valor}, self.ruta)

        for consulta in ("", "abc", "-1", "0", "1.5"):
            with self.subTest(consulta=consulta), self.assertRaisesRegex(ValueError, "ID"):
                buscar_bus(consulta, self.ruta)

        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_ids_con_saltos(self) -> None:
        guardar_registros(self.ruta, [{**self.datos, "capacidad": 12, "id_bus": 8}])
        nuevo = registrar_bus({**self.datos, "patente": "GH3456"}, self.ruta)
        self.assertEqual(nuevo["id_bus"], 9)

    def test_registro_danado_se_conserva(self) -> None:
        guardar_registros(self.ruta, [{"id_bus": 1, "patente": "ABCD12"}])
        antes = self.ruta.read_bytes()

        with self.assertRaisesRegex(ValueError, "buses.json"):
            registrar_bus({**self.datos, "patente": "EF3456"}, self.ruta)

        self.assertEqual(self.ruta.read_bytes(), antes)


class PruebasViajes(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        datos = cargar_datos(self.carpeta)

        # Así comprobamos que el viaje usa los ID guardados y no los números 1 y 6.
        ciudades = datos["ciudades"]
        ciudades[0]["id_ciudad"] = 15
        ciudades[-1]["id_ciudad"] = 27
        guardar_registros(self.carpeta / "ciudades.json", ciudades[::-1])

        self.bus = {"patente": "ABCD12", "capacidad": 12, "estado": "disponible"}
        registrar_bus(self.bus, self.carpeta / "buses.json")
        self.ida = {
            "id_bus": 1, "fecha": "2028-02-29", "hora": "09:30",
            "id_origen": 15, "id_destino": 27, "tarifa_base": 10000,
        }

    def test_ida_y_regreso_persisten(self) -> None:
        self.assertEqual(cargar_agenda(self.carpeta)["viajes"], [])
        ida = programar_viaje(self.ida, self.carpeta)
        vuelta = programar_viaje({
            **self.ida, "id_origen": 27, "id_destino": 15, "hora": "19:15", "tarifa_base": 12500,
        }, self.carpeta)

        self.assertEqual(ida, {**self.ida, "id_viaje": 1})
        self.assertEqual(vuelta["id_viaje"], 2)
        self.assertEqual(vuelta["tarifa_base"], 12500)
        self.assertEqual(cargar_agenda(self.carpeta)["viajes"], [ida, vuelta])

    def test_bus_inexistente_o_no_disponible(self) -> None:
        registrar_bus({**self.bus, "patente": "EF3456", "estado": "no disponible"}, self.carpeta / "buses.json")
        for id_bus in (2, 30):
            with self.subTest(id_bus=id_bus), self.assertRaisesRegex(ValueError, "bus"):
                programar_viaje({**self.ida, "id_bus": id_bus}, self.carpeta)

        self.assertEqual(cargar_agenda(self.carpeta)["viajes"], [])

    def test_salidas_en_el_mismo_horario(self) -> None:
        programar_viaje(self.ida, self.carpeta)
        ruta = self.carpeta / "viajes.json"
        antes = ruta.read_bytes()

        with self.assertRaisesRegex(ValueError, "ya tiene una salida"):
            programar_viaje({**self.ida, "id_origen": 27, "id_destino": 15}, self.carpeta)
        self.assertEqual(ruta.read_bytes(), antes)

        registrar_bus({**self.bus, "patente": "EF3456"}, self.carpeta / "buses.json")
        otro = programar_viaje({**self.ida, "id_bus": 2}, self.carpeta)
        self.assertEqual(otro["id_viaje"], 2)

    def test_datos_invalidos(self) -> None:
        casos = {
            "fecha": ("2027-02-29", "2026-04-31", "25/11/2026", "2026-1-05"),
            "hora": ("24:00", "12:60", "9:00"),
            "id_origen": (2, 27, 99),
            "id_destino": (3, 15, 99),
            "tarifa_base": (0, -1, "12.5", True),
        }
        for campo, valores in casos.items():
            for valor in valores:
                with self.subTest(campo=campo, valor=valor), self.assertRaises(ValueError):
                    programar_viaje({**self.ida, campo: valor}, self.carpeta)

        self.assertEqual(cargar_agenda(self.carpeta)["viajes"], [])

    def test_viaje_con_referencia_danada(self) -> None:
        ruta = self.carpeta / "viajes.json"
        guardar_registros(ruta, [{**self.ida, "id_viaje": 8, "id_bus": 99}])
        antes = ruta.read_bytes()
        with self.assertRaisesRegex(ValueError, "viajes.json"):
            programar_viaje(self.ida, self.carpeta)
        self.assertEqual(ruta.read_bytes(), antes)

    def test_tarifas_del_enunciado(self) -> None:
        ciudades = cargar_agenda(self.carpeta)["ciudades"]
        regreso = {**self.ida, "id_origen": 27, "id_destino": 15}
        casos = [
            (self.ida, 15, 27, 10000),  # Concepción a Santiago
            (self.ida, 2, 27, 9000),    # Chillán a Santiago
            (regreso, 27, 5, 6000),     # Santiago a Rancagua
            (self.ida, 15, 4, 8000),    # Concepción a Talca
            (self.ida, 2, 4, 7000),     # Chillán a Talca
            (regreso, 4, 3, 6000),      # Talca a Linares
        ]
        for viaje, embarque, bajada, esperado in casos:
            with self.subTest(embarque=embarque, bajada=bajada):
                self.assertEqual(calcular_tarifa(viaje, ciudades, embarque, bajada), esperado)

    def test_tarifa_configurable_y_redondeo(self) -> None:
        ciudades = cargar_agenda(self.carpeta)["ciudades"]
        ida = {**self.ida, "tarifa_base": 10005}
        regreso = {**ida, "id_origen": 27, "id_destino": 15}

        # El 70 % de 10005 es 7003,5 pesos, en ambos sentidos.
        self.assertEqual(calcular_tarifa(ida, ciudades, 2, 4), 7004)
        self.assertEqual(calcular_tarifa(regreso, ciudades, 4, 2), 7004)
        self.assertEqual(calcular_tarifa(ida, ciudades, 15, 27), 10005)
        self.assertEqual(calcular_tarifa({**ida, "tarifa_base": 10004}, ciudades, 2, 3), 6002)

    def test_tarifa_rechaza_tramos_invalidos(self) -> None:
        ciudades = cargar_agenda(self.carpeta)["ciudades"]
        regreso = {**self.ida, "id_origen": 27, "id_destino": 15}
        casos = [
            (self.ida, 2, 2), (self.ida, 4, 2), (regreso, 2, 4),
            (self.ida, 99, 27), (regreso, 27, 99), (self.ida, "abc", 27), (self.ida, 2, True),
        ]
        for viaje, embarque, bajada in casos:
            with self.subTest(embarque=embarque, bajada=bajada), self.assertRaises(ValueError):
                calcular_tarifa(viaje, ciudades, embarque, bajada)


class PruebasDisponibilidad(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.ruta = Path(temporal.name) / "pasajes.json"

        ciudades = ciudades_iniciales()
        ciudades[0]["id_ciudad"] = 20
        self.ida = {"id_viaje": 7, "id_bus": 3, "id_origen": 20, "id_destino": 6, "tarifa_base": 10000}
        self.regreso = {**self.ida, "id_viaje": 8, "id_origen": 6, "id_destino": 20}
        self.agenda = {"ciudades": ciudades, "buses": [{"id_bus": 3, "capacidad": 2}]}

    def pasaje(self, viaje: dict, asiento: int, origen: int, destino: int, numero: int = 1) -> dict:
        return {
            "id_pasaje": numero, "id_cliente": numero, "id_viaje": viaje["id_viaje"],
            "asiento": asiento, "id_origen": origen, "id_destino": destino, "estado": "vigente",
            "valor": calcular_tarifa(viaje, self.agenda["ciudades"], origen, destino),
        }

    def consultar(self, viaje: dict, origen: int, destino: int) -> tuple[list[int], list[int]]:
        return disponibilidad_por_tramo(viaje, self.agenda, origen, destino, self.ruta)

    def test_sin_ventas_y_con_todos_ocupados(self) -> None:
        guardar_registros(self.ruta, [])
        self.assertEqual(self.consultar(self.ida, 20, 4), ([1, 2], []))

        # En cada segmento hay un asiento libre, pero ninguno sirve para todo el tramo.
        guardar_registros(self.ruta, [
            self.pasaje(self.ida, 1, 20, 2),
            self.pasaje(self.ida, 2, 2, 4, 2),
        ])
        self.assertEqual(self.consultar(self.ida, 20, 2), ([2], [1]))
        self.assertEqual(self.consultar(self.ida, 2, 4), ([1], [2]))
        self.assertEqual(self.consultar(self.ida, 20, 4), ([], [1, 2]))

    def test_espacio_entre_dos_ventas_del_mismo_asiento(self) -> None:
        guardar_registros(self.ruta, [
            self.pasaje(self.ida, 1, 20, 2),
            self.pasaje(self.ida, 1, 4, 6, 2),
        ])
        antes = self.ruta.read_bytes()
        self.assertEqual(self.consultar(self.ida, 2, 4), ([1, 2], []))
        self.assertEqual(self.consultar(self.ida, 3, 5), ([2], [1]))
        self.assertEqual(self.consultar(self.ida, 20, 6), ([2], [1]))
        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_identico_contenido_y_superpuesto(self) -> None:
        guardar_registros(self.ruta, [self.pasaje(self.ida, 2, 2, 5)])
        for origen, destino in ((2, 5), (3, 4), (20, 3), (4, 6)):
            with self.subTest(origen=origen, destino=destino):
                self.assertEqual(self.consultar(self.ida, origen, destino), ([1], [2]))

    def test_otro_viaje_regreso_y_anulados(self) -> None:
        pasaje = self.pasaje(self.regreso, 1, 6, 4)
        guardar_registros(self.ruta, [pasaje])
        self.assertEqual(self.consultar(self.ida, 4, 6), ([1, 2], []))
        self.assertEqual(self.consultar(self.regreso, 5, 3), ([2], [1]))
        self.assertEqual(self.consultar(self.regreso, 4, 20), ([1, 2], []))

        pasaje["estado"] = "anulado"
        guardar_registros(self.ruta, [pasaje])
        self.assertEqual(self.consultar(self.regreso, 5, 3), ([1, 2], []))

    def test_tramo_invalido(self) -> None:
        for origen, destino in ((2, 2), (6, 20), (99, 6)):
            with self.subTest(origen=origen, destino=destino), self.assertRaises(ValueError):
                self.consultar(self.ida, origen, destino)

    def test_pasaje_danado(self) -> None:
        pasaje = self.pasaje(self.ida, 1, 2, 4)
        for campo, valor in (("asiento", 3), ("estado", ""), ("id_destino", 99), ("id_viaje", None)):
            guardar_registros(self.ruta, [{**pasaje, campo: valor}])
            with self.subTest(campo=campo), self.assertRaisesRegex(ValueError, "pasajes.json"):
                self.consultar(self.ida, 20, 6)


class PruebasVenta(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.ruta = self.carpeta / "pasajes.json"
        cargar_datos(self.carpeta)

        registrar_cliente({
            "rut": "12345678-5", "nombres": "Ana", "apellido_paterno": "Soto",
            "apellido_materno": "Díaz", "contacto": "ana@example.com",
        }, self.carpeta / "clientes.json")
        registrar_bus({"patente": "ABCD12", "capacidad": 2, "estado": "disponible"},
                      self.carpeta / "buses.json")
        viaje = {
            "id_bus": 1, "fecha": "2026-11-27", "hora": "09:00",
            "id_origen": 1, "id_destino": 6, "tarifa_base": 10005,
        }
        programar_viaje(viaje, self.carpeta)
        programar_viaje({**viaje, "hora": "18:00", "id_origen": 6, "id_destino": 1}, self.carpeta)
        self.venta = {"id_cliente": 1, "id_viaje": 1, "id_origen": 2, "id_destino": 4, "asiento": 2}

    def test_se_guarda_el_asiento_elegido_y_la_tarifa(self) -> None:
        pasaje = vender_pasaje({**self.venta, "asiento": "2"}, self.carpeta)
        esperado = {**self.venta, "id_pasaje": 1, "valor": 7004, "estado": "vigente"}
        self.assertEqual(pasaje, esperado)
        self.assertEqual(cargar_datos(self.carpeta)["pasajes"], [esperado])

    def test_se_rechaza_el_cruce_y_se_admite_el_relevo(self) -> None:
        primero = vender_pasaje(self.venta, self.carpeta)
        antes = self.ruta.read_bytes()
        with self.assertRaisesRegex(ValueError, "ocupado"):
            vender_pasaje({**self.venta, "id_origen": 3, "id_destino": 5}, self.carpeta)
        self.assertEqual(self.ruta.read_bytes(), antes)

        relevo = vender_pasaje({**self.venta, "id_origen": 4, "id_destino": 6}, self.carpeta)
        vuelta = vender_pasaje({**self.venta, "id_viaje": 2, "id_origen": 4, "id_destino": 2}, self.carpeta)
        self.assertEqual([p["id_pasaje"] for p in (primero, relevo, vuelta)], [1, 2, 3])
        self.assertEqual(leer_registros(self.ruta), [primero, relevo, vuelta])

    def test_el_anulado_conserva_su_id_y_libera_el_asiento(self) -> None:
        anulado = {**self.venta, "id_pasaje": 9, "valor": 7004, "estado": "anulado"}
        guardar_registros(self.ruta, [anulado])
        nuevo = vender_pasaje(self.venta, self.carpeta)
        self.assertEqual(nuevo["id_pasaje"], 10)
        self.assertEqual(leer_registros(self.ruta), [anulado, nuevo])

    def test_venta_invalida_conserva_el_archivo(self) -> None:
        antes = self.ruta.read_bytes()
        casos = (
            {"id_cliente": 99}, {"id_viaje": 99}, {"id_origen": 7},
            {"id_origen": 4}, {"id_origen": 5}, {"asiento": 0},
            {"asiento": 3}, {"asiento": "1.5"},
        )
        for cambio in casos:
            with self.subTest(cambio=cambio), self.assertRaises(ValueError):
                vender_pasaje({**self.venta, **cambio}, self.carpeta)
            self.assertEqual(self.ruta.read_bytes(), antes)

    def test_id_repetido_conserva_las_ventas_anteriores(self) -> None:
        viejo = {**self.venta, "id_pasaje": 4, "valor": 7004, "estado": "anulado"}
        guardar_registros(self.ruta, [viejo, viejo])
        antes = self.ruta.read_bytes()
        with self.assertRaisesRegex(ValueError, "ID de pasaje"):
            vender_pasaje(self.venta, self.carpeta)
        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_anular_el_tramo_intermedio_y_volver_a_venderlo(self) -> None:
        primero = vender_pasaje({**self.venta, "id_origen": 1, "id_destino": 2}, self.carpeta)
        medio = vender_pasaje(self.venta, self.carpeta)
        ultimo = vender_pasaje({**self.venta, "id_origen": 4, "id_destino": 6}, self.carpeta)
        otro_asiento = vender_pasaje({**self.venta, "asiento": 1}, self.carpeta)
        anulado = anular_pasaje(str(medio["id_pasaje"]), self.carpeta)

        self.assertEqual(anulado, {**medio, "estado": "anulado"})
        self.assertEqual(cargar_datos(self.carpeta)["pasajes"], [primero, anulado, ultimo, otro_asiento])

        agenda = cargar_agenda(self.carpeta)
        viaje = agenda["viajes"][0]
        self.assertEqual(disponibilidad_por_tramo(viaje, agenda, 2, 4, self.ruta), ([2], [1]))
        for origen, destino in ((1, 2), (4, 6)):
            with self.subTest(origen=origen, destino=destino):
                self.assertEqual(disponibilidad_por_tramo(viaje, agenda, origen, destino, self.ruta), ([1], [2]))

        nuevo = vender_pasaje(self.venta, self.carpeta)
        self.assertGreater(nuevo["id_pasaje"], otro_asiento["id_pasaje"])
        self.assertEqual(disponibilidad_por_tramo(viaje, agenda, 2, 4, self.ruta), ([], [1, 2]))

    def test_anulacion_repetida_o_numero_invalido(self) -> None:
        pasaje = vender_pasaje(self.venta, self.carpeta)
        anular_pasaje(pasaje["id_pasaje"], self.carpeta)
        vender_pasaje(self.venta, self.carpeta)
        antes = self.ruta.read_bytes()

        for numero, mensaje in ((1, "ya está anulado"), (99, "No existe"), ("abc", "entero positivo")):
            with self.subTest(numero=numero), self.assertRaisesRegex(ValueError, mensaje):
                anular_pasaje(numero, self.carpeta)
            self.assertEqual(self.ruta.read_bytes(), antes)

    def test_anulacion_con_estado_o_id_danado(self) -> None:
        pasaje = vender_pasaje(self.venta, self.carpeta)
        for registros in ([{**pasaje, "estado": "desconocido"}], [pasaje, pasaje]):
            guardar_registros(self.ruta, registros)
            antes = self.ruta.read_bytes()
            with self.subTest(registros=registros), self.assertRaisesRegex(ValueError, "pasajes.json"):
                anular_pasaje(pasaje["id_pasaje"], self.carpeta)
            self.assertEqual(self.ruta.read_bytes(), antes)

    def test_reporte_sin_ventas_y_con_todas_anuladas(self) -> None:
        self.assertEqual(reporte_por_viaje(1, self.ruta), ([], 0))

        primero = vender_pasaje(self.venta, self.carpeta)
        segundo = vender_pasaje({**self.venta, "asiento": 1}, self.carpeta)
        anulado_1 = anular_pasaje(primero["id_pasaje"], self.carpeta)
        anulado_2 = anular_pasaje(segundo["id_pasaje"], self.carpeta)
        self.assertEqual(reporte_por_viaje(1, self.ruta), ([anulado_1, anulado_2], 0))

    def test_reporte_separa_viajes_y_suma_solo_los_vigentes(self) -> None:
        primero = vender_pasaje(self.venta, self.carpeta)
        segundo = vender_pasaje({**self.venta, "id_origen": 4, "id_destino": 6}, self.carpeta)
        regreso = vender_pasaje({**self.venta, "id_viaje": 2, "id_origen": 6, "id_destino": 1}, self.carpeta)
        self.assertEqual(reporte_por_viaje(1, self.ruta), ([primero, segundo], 14008))

        anulado = anular_pasaje(primero["id_pasaje"], self.carpeta)
        reemplazo = vender_pasaje({**self.venta, "id_origen": 3}, self.carpeta)
        antes = self.ruta.read_bytes()
        self.assertEqual(reporte_por_viaje(1, self.ruta), ([anulado, segundo, reemplazo], 13007))
        self.assertEqual(reporte_por_viaje(2, self.ruta), ([regreso], 10005))
        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_reporte_usa_el_precio_guardado(self) -> None:
        pasaje = vender_pasaje(self.venta, self.carpeta)
        ruta_viajes = self.carpeta / "viajes.json"
        viajes = leer_registros(ruta_viajes)
        viajes[0]["tarifa_base"] = 20000
        guardar_registros(ruta_viajes, viajes)
        self.assertEqual(reporte_por_viaje(1, self.ruta), ([pasaje], 7004))


class PruebasNomina(unittest.TestCase):
    def setUp(self) -> None:
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.ciudades = cargar_datos(self.carpeta)["ciudades"]
        for rut, nombres, paterno, materno in (
            ("1-9", "Ana", "Pérez", "Soto"), ("2-7", "Álvaro", "Pérez", "Vega"),
            ("3-5", "Ana", "Águila", "Díaz"), ("4-3", "ANA", "pérez", "Soto"),
        ):
            registrar_cliente({
                "rut": rut, "nombres": nombres, "apellido_paterno": paterno,
                "apellido_materno": materno, "contacto": "prueba@example.com",
            }, self.carpeta / "clientes.json")

        registrar_bus({"patente": "ABCD12", "capacidad": 12, "estado": "disponible"}, self.carpeta / "buses.json")
        self.ida = programar_viaje({
            "id_bus": 1, "fecha": "2026-11-27", "hora": "09:00",
            "id_origen": 1, "id_destino": 6, "tarifa_base": 10000,
        }, self.carpeta)
        self.vuelta = programar_viaje({**self.ida, "hora": "18:00", "id_origen": 6, "id_destino": 1}, self.carpeta)

    def vender(self, cliente: int, asiento: int, origen: int, destino: int, viaje: int = 1) -> dict:
        return vender_pasaje({
            "id_cliente": cliente, "id_viaje": viaje, "asiento": asiento,
            "id_origen": origen, "id_destino": destino,
        }, self.carpeta)

    def test_tres_ordenes_con_empates(self) -> None:
        self.vender(1, 10, 1, 2)
        self.vender(4, 10, 2, 4)
        self.vender(2, 2, 1, 4)
        self.vender(3, 3, 4, 6)
        self.vender(1, 2, 4, 6)

        # El archivo está al revés para comprobar que el último desempate usa el ID.
        ruta = self.carpeta / "pasajes.json"
        guardar_registros(ruta, leer_registros(ruta)[::-1])
        archivos = {ruta: ruta.read_bytes() for ruta in self.carpeta.glob("*.json")}
        filas = nomina_por_viaje(self.ida, self.ciudades, self.carpeta)
        for criterio, esperado in (
            ("apellido", [4, 5, 1, 2, 3]), ("nombres", [3, 4, 5, 1, 2]), ("asiento", [5, 3, 4, 1, 2]),
        ):
            with self.subTest(criterio=criterio):
                ordenadas = ordenar_nomina_burbuja(filas, criterio)
                self.assertEqual([fila["id_pasaje"] for fila in ordenadas], esperado)
        self.assertEqual([fila["id_pasaje"] for fila in filas], [5, 4, 3, 2, 1])
        for ruta, antes in archivos.items():
            self.assertEqual(ruta.read_bytes(), antes)

    def test_asiento_repetido_con_destinos_distintos(self) -> None:
        self.vender(2, 10, 1, 2)
        self.vender(1, 10, 2, 4)
        anulado = self.vender(3, 2, 2, 3)
        anular_pasaje(anulado["id_pasaje"], self.carpeta)
        self.vender(4, 10, 5, 3, self.vuelta["id_viaje"])

        ida = nomina_por_viaje(self.ida, self.ciudades, self.carpeta)
        self.assertEqual([(f["asiento"], f["nombres"], f["embarque"], f["destino"]) for f in ida], [
            (10, "Álvaro", "Concepción", "Chillán"), (10, "Ana", "Chillán", "Talca"),
        ])
        vuelta = nomina_por_viaje(self.vuelta, self.ciudades, self.carpeta)
        self.assertEqual(len(vuelta), 1)
        self.assertEqual((vuelta[0]["nombres"], vuelta[0]["embarque"], vuelta[0]["destino"]),
                         ("ANA", "Rancagua", "Linares"))

    def test_nomina_vacia_y_solo_anulados(self) -> None:
        self.assertEqual(nomina_por_viaje(self.ida, self.ciudades, self.carpeta), [])
        vendido = self.vender(1, 1, 1, 6)
        anular_pasaje(vendido["id_pasaje"], self.carpeta)
        self.assertEqual(nomina_por_viaje(self.ida, self.ciudades, self.carpeta), [])

    def test_acentos_y_enie(self) -> None:
        self.assertEqual(texto_alfabetico("ÁNGELA"), texto_alfabetico("Angela"))
        self.assertEqual(texto_alfabetico("Güemes"), texto_alfabetico("Guemes"))
        self.assertLess(texto_alfabetico("Núñez"), texto_alfabetico("Ñanco"))
        self.assertLess(texto_alfabetico("Ñanco"), texto_alfabetico("Orellana"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
