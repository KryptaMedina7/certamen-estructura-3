from pathlib import Path

from algoritmos import buscar_secuencial
from archivos import CARPETA_DATOS, guardar_registros, leer_registros, turno_escritura
from gestion import entero_positivo, leer_clientes, siguiente_id
from viajes import calcular_tarifa, cargar_agenda, posiciones_del_tramo


def disponibilidad_por_tramo(
    viaje: dict, agenda: dict[str, list[dict]], embarque: str | int, bajada: str | int,
    ruta: Path = CARPETA_DATOS / "pasajes.json",
) -> tuple[list[int], list[int]]:
    pasajes = leer_registros(ruta) or []
    return asientos_del_tramo(viaje, agenda, embarque, bajada, pasajes, ruta.name)


def asientos_del_tramo(
    viaje: dict, agenda: dict[str, list[dict]], embarque: str | int, bajada: str | int,
    pasajes: list[dict], archivo: str = "pasajes.json",
) -> tuple[list[int], list[int]]:
    ciudades = agenda["ciudades"]
    bus = buscar_secuencial(agenda["buses"], "id_bus", viaje["id_bus"])
    if bus is None:
        raise ValueError("El bus de este viaje no está registrado.")

    # Ordenamos los dos extremos para poder comparar igual en la ida y en el regreso.
    inicio, fin = sorted(posiciones_del_tramo(viaje, ciudades, embarque, bajada))
    ocupados = set()

    for pasaje in pasajes:
        id_viaje = pasaje.get("id_viaje")
        if type(id_viaje) is not int or id_viaje < 1:
            raise ValueError(f"Hay un pasaje sin un ID de viaje válido en {archivo}.")
        if id_viaje != viaje["id_viaje"] or pasaje.get("estado") == "anulado":
            continue
        if pasaje.get("estado") != "vigente":
            raise ValueError(f"Hay un pasaje con estado inválido en {archivo}.")

        asiento = pasaje.get("asiento")
        if type(asiento) is not int or not 1 <= asiento <= bus["capacidad"]:
            raise ValueError(f"Hay un asiento fuera de rango en {archivo}.")

        try:
            tramo_vendido = posiciones_del_tramo(
                viaje, ciudades, pasaje.get("id_origen"), pasaje.get("id_destino")
            )
        except ValueError as error:
            raise ValueError(f"Revisa el tramo de un pasaje en {archivo}. {error}") from error

        desde, hasta = sorted(tramo_vendido)
        # Si uno baja justo donde sube el otro, no comparten ningún segmento.
        if inicio < hasta and desde < fin:
            ocupados.add(asiento)

    asientos = range(1, bus["capacidad"] + 1)
    disponibles = [asiento for asiento in asientos if asiento not in ocupados]
    return disponibles, sorted(ocupados)


def validar_asiento(numero: str | int, disponibles: list[int], ocupados: list[int]) -> int:
    asiento = entero_positivo(numero, "El asiento")
    if asiento in ocupados:
        raise ValueError(f"El asiento {asiento} está ocupado en ese tramo.")
    if asiento not in disponibles:
        raise ValueError("Ese asiento está fuera de la capacidad del bus.")
    return asiento


def leer_pasajes(ruta: Path = CARPETA_DATOS / "pasajes.json") -> list[dict]:
    pasajes = leer_registros(ruta) or []
    ids = set()
    for pasaje in pasajes:
        numero = pasaje.get("id_pasaje")
        if type(numero) is not int or numero < 1 or numero in ids:
            raise ValueError(f"Hay un ID de pasaje inválido o repetido en {ruta.name}.")
        ids.add(numero)
    return pasajes


def vender_pasaje(datos: dict, carpeta: Path = CARPETA_DATOS) -> dict:
    id_cliente = entero_positivo(datos.get("id_cliente"), "El ID del cliente")
    id_viaje = entero_positivo(datos.get("id_viaje"), "El ID del viaje")
    origen = entero_positivo(datos.get("id_origen"), "El ID de embarque")
    destino = entero_positivo(datos.get("id_destino"), "El ID de bajada")
    ruta = carpeta / "pasajes.json"

    with turno_escritura(carpeta):
        clientes = leer_clientes(carpeta / "clientes.json")
        cliente = buscar_secuencial(clientes, "id_cliente", id_cliente)
        if cliente is None:
            raise ValueError("No existe un cliente con ese ID.")

        agenda = cargar_agenda(carpeta)
        viaje = buscar_secuencial(agenda["viajes"], "id_viaje", id_viaje)
        if viaje is None:
            raise ValueError("No existe un viaje con ese ID.")

        # Otra ventana pudo vender el asiento mientras se elegía en el menú.
        pasajes = leer_pasajes(ruta)
        disponibles, ocupados = asientos_del_tramo(viaje, agenda, origen, destino, pasajes)
        asiento = validar_asiento(datos.get("asiento"), disponibles, ocupados)

        nuevo = {
            "id_pasaje": siguiente_id(pasajes, "id_pasaje"),
            "id_cliente": id_cliente, "id_viaje": id_viaje,
            "id_origen": origen, "id_destino": destino, "asiento": asiento,
            "valor": calcular_tarifa(viaje, agenda["ciudades"], origen, destino),
            "estado": "vigente",
        }
        pasajes.append(nuevo)
        guardar_registros(ruta, pasajes)

    return nuevo


def buscar_pasaje_vigente(pasajes: list[dict], numero: str | int) -> dict:
    numero = entero_positivo(numero, "El número de pasaje")
    pasaje = buscar_secuencial(pasajes, "id_pasaje", numero)
    if pasaje is None:
        raise ValueError("No existe un pasaje con ese número.")
    if pasaje.get("estado") == "anulado":
        raise ValueError(f"El pasaje {numero} ya está anulado.")
    if pasaje.get("estado") != "vigente":
        raise ValueError(f"Revisa el estado del pasaje {numero} en pasajes.json.")
    return pasaje


def anular_pasaje(numero: str | int, carpeta: Path = CARPETA_DATOS) -> dict:
    ruta = carpeta / "pasajes.json"
    with turno_escritura(carpeta):
        pasajes = leer_pasajes(ruta)
        pasaje = buscar_pasaje_vigente(pasajes, numero)

        # La disponibilidad se calcula a partir de los pasajes que siguen vigentes.
        pasaje["estado"] = "anulado"
        guardar_registros(ruta, pasajes)

    return pasaje


def leer_pasajes_del_viaje(id_viaje: int, ruta: Path) -> list[dict]:
    pasajes_del_viaje = []

    for pasaje in leer_pasajes(ruta):
        viaje = pasaje.get("id_viaje")
        if type(viaje) is not int or viaje < 1:
            raise ValueError(f"Revisa el viaje del pasaje {pasaje['id_pasaje']} en {ruta.name}.")
        if viaje != id_viaje:
            continue

        estado = pasaje.get("estado")
        valor = pasaje.get("valor")
        if estado not in ("vigente", "anulado") or type(valor) is not int or valor < 1:
            raise ValueError(f"Revisa el estado y el valor del pasaje {pasaje['id_pasaje']} en {ruta.name}.")

        pasajes_del_viaje.append(pasaje)
    return pasajes_del_viaje


def reporte_por_viaje(id_viaje: int, ruta: Path = CARPETA_DATOS / "pasajes.json") -> tuple[list[dict], int]:
    pasajes = leer_pasajes_del_viaje(id_viaje, ruta)
    recaudacion = sum(pasaje["valor"] for pasaje in pasajes if pasaje["estado"] == "vigente")
    return pasajes, recaudacion


def nomina_por_viaje(viaje: dict, ciudades: list[dict], carpeta: Path = CARPETA_DATOS) -> list[dict]:
    clientes = {c["id_cliente"]: c for c in leer_clientes(carpeta / "clientes.json")}
    paradas = {c["id_ciudad"]: c["nombre"] for c in ciudades}
    filas = []

    for pasaje in leer_pasajes_del_viaje(viaje["id_viaje"], carpeta / "pasajes.json"):
        if pasaje["estado"] == "anulado":
            continue

        id_cliente = entero_positivo(pasaje.get("id_cliente"), "El ID del cliente")
        cliente = clientes.get(id_cliente)
        if cliente is None:
            raise ValueError(f"No se encontró al cliente del pasaje {pasaje['id_pasaje']}.")

        origen = entero_positivo(pasaje.get("id_origen"), "El ID de embarque")
        destino = entero_positivo(pasaje.get("id_destino"), "El ID de bajada")
        posiciones_del_tramo(viaje, ciudades, origen, destino)

        # Cada pasaje aporta una fila, incluso si el asiento se usa en otro tramo.
        filas.append({
            "id_pasaje": pasaje["id_pasaje"],
            "asiento": entero_positivo(pasaje.get("asiento"), "El asiento"),
            "apellido_paterno": cliente["apellido_paterno"],
            "apellido_materno": cliente["apellido_materno"],
            "nombres": cliente["nombres"],
            "embarque": paradas[origen],
            "destino": paradas[destino],
        })

    return filas
