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
        pasajes = leer_registros(ruta) or []
        disponibles, ocupados = asientos_del_tramo(viaje, agenda, origen, destino, pasajes)
        asiento = validar_asiento(datos.get("asiento"), disponibles, ocupados)

        ids = set()
        for pasaje in pasajes:
            numero = pasaje.get("id_pasaje")
            if type(numero) is not int or numero < 1 or numero in ids:
                raise ValueError("Hay un ID de pasaje inválido o repetido en pasajes.json.")
            ids.add(numero)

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
