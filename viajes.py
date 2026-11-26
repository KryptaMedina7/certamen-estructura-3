import re
from datetime import datetime
from pathlib import Path

from algoritmos import buscar_secuencial
from archivos import CARPETA_DATOS, guardar_registros, leer_registros, revisar_ciudades, turno_escritura
from gestion import entero_positivo, leer_buses, siguiente_id


def preparar_viaje(datos: dict, ciudades: list[dict]) -> dict:
    id_bus = entero_positivo(datos.get("id_bus"), "El ID del bus")
    origen = entero_positivo(datos.get("id_origen"), "El ID de origen")
    destino = entero_positivo(datos.get("id_destino"), "El ID de destino")
    tarifa = entero_positivo(datos.get("tarifa_base"), "La tarifa base")

    # El catálogo viene ordenado por posición. Los ID de sus extremos pueden variar.
    sur = ciudades[0]["id_ciudad"]
    norte = ciudades[-1]["id_ciudad"]
    if (origen, destino) not in ((sur, norte), (norte, sur)):
        raise ValueError("El viaje debe recorrer la ruta completa entre Concepción y Santiago.")

    fecha = datos.get("fecha")
    hora = datos.get("hora")
    if not isinstance(fecha, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", fecha):
        raise ValueError("Escribe la fecha como AAAA-MM-DD.")
    if not isinstance(hora, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", hora):
        raise ValueError("Escribe la hora como HH:MM.")
    try:
        datetime.strptime(f"{fecha} {hora}", "%Y-%m-%d %H:%M")
    except ValueError as error:
        raise ValueError("La fecha o la hora de salida no es válida.") from error

    return {
        "id_bus": id_bus, "fecha": fecha, "hora": hora,
        "id_origen": origen, "id_destino": destino, "tarifa_base": tarifa,
    }


def salida_del_bus(viaje: dict) -> tuple[int, str, str]:
    return viaje["id_bus"], viaje["fecha"], viaje["hora"]


def cargar_agenda(carpeta: Path = CARPETA_DATOS) -> dict[str, list[dict]]:
    ciudades = revisar_ciudades(leer_registros(carpeta / "ciudades.json") or [])
    buses = leer_buses(carpeta / "buses.json")
    viajes = leer_registros(carpeta / "viajes.json") or []

    ids_buses = {bus["id_bus"] for bus in buses}
    ids_viajes = set()
    salidas = set()
    for viaje in viajes:
        identificador = viaje.get("id_viaje")
        if type(identificador) is not int or identificador < 1 or identificador in ids_viajes:
            raise ValueError("Hay un ID de viaje inválido o repetido en viajes.json.")

        try:
            viaje.update(preparar_viaje(viaje, ciudades))
        except ValueError as error:
            raise ValueError(f"Revisa el viaje {identificador} en viajes.json. {error}") from error

        if viaje["id_bus"] not in ids_buses:
            raise ValueError(f"El viaje {identificador} de viajes.json tiene un bus inexistente.")
        if salida_del_bus(viaje) in salidas:
            raise ValueError("Hay dos salidas del mismo bus a la misma hora en viajes.json.")

        ids_viajes.add(identificador)
        salidas.add(salida_del_bus(viaje))

    return {"ciudades": ciudades, "buses": buses, "viajes": viajes}


def programar_viaje(datos: dict, carpeta: Path = CARPETA_DATOS) -> dict:
    with turno_escritura(carpeta):
        agenda = cargar_agenda(carpeta)
        nuevo = preparar_viaje(datos, agenda["ciudades"])
        bus = buscar_secuencial(agenda["buses"], "id_bus", nuevo["id_bus"])

        if bus is None:
            raise ValueError("No existe un bus con ese ID.")
        if bus["estado"] != "disponible":
            raise ValueError("El bus no está disponible para programar una salida.")

        viajes = agenda["viajes"]
        horario = salida_del_bus(nuevo)
        for viaje in viajes:
            if salida_del_bus(viaje) == horario:
                raise ValueError("Ese bus ya tiene una salida en esa fecha y hora.")

        nuevo["id_viaje"] = siguiente_id(viajes, "id_viaje")
        viajes.append(nuevo)
        guardar_registros(carpeta / "viajes.json", viajes)

    return nuevo


def posiciones_del_tramo(
    viaje: dict, ciudades: list[dict], embarque: str | int, bajada: str | int
) -> tuple[int, int]:
    embarque = entero_positivo(embarque, "El ID de embarque")
    bajada = entero_positivo(bajada, "El ID de bajada")
    posiciones = {ciudad["id_ciudad"]: ciudad["posicion"] for ciudad in ciudades}

    if embarque not in posiciones or bajada not in posiciones:
        raise ValueError("La ciudad de embarque o de bajada no existe.")
    if embarque == bajada:
        raise ValueError("El embarque y la bajada deben ser en ciudades distintas.")

    inicio = posiciones[viaje["id_origen"]]
    fin = posiciones[viaje["id_destino"]]
    desde = posiciones[embarque]
    hasta = posiciones[bajada]

    if not (inicio <= desde < hasta <= fin or fin <= hasta < desde <= inicio):
        raise ValueError("El tramo debe seguir el sentido del viaje.")

    return desde, hasta


def calcular_tarifa(viaje: dict, ciudades: list[dict], embarque: str | int, bajada: str | int) -> int:
    desde, hasta = posiciones_del_tramo(viaje, ciudades, embarque, bajada)
    segmentos_totales = len(ciudades) - 1
    segmentos_sin_usar = segmentos_totales - abs(hasta - desde)
    porcentaje = 100 - 10 * segmentos_sin_usar

    # Se redondea una sola vez al peso más cercano. Medio peso se redondea hacia arriba.
    return (viaje["tarifa_base"] * porcentaje + 50) // 100
