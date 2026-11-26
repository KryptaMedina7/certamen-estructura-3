from pathlib import Path

from algoritmos import buscar_secuencial
from archivos import CARPETA_DATOS, leer_registros
from viajes import posiciones_del_tramo


def disponibilidad_por_tramo(
    viaje: dict, agenda: dict[str, list[dict]], embarque: str | int, bajada: str | int,
    ruta: Path = CARPETA_DATOS / "pasajes.json",
) -> tuple[list[int], list[int]]:
    ciudades = agenda["ciudades"]
    bus = buscar_secuencial(agenda["buses"], "id_bus", viaje["id_bus"])
    if bus is None:
        raise ValueError("El bus de este viaje no está registrado.")

    # Ordenamos los dos extremos para poder comparar igual en la ida y en el regreso.
    inicio, fin = sorted(posiciones_del_tramo(viaje, ciudades, embarque, bajada))
    ocupados = set()

    for pasaje in leer_registros(ruta) or []:
        id_viaje = pasaje.get("id_viaje")
        if type(id_viaje) is not int or id_viaje < 1:
            raise ValueError(f"Hay un pasaje sin un ID de viaje válido en {ruta.name}.")
        if id_viaje != viaje["id_viaje"] or pasaje.get("estado") == "anulado":
            continue
        if pasaje.get("estado") != "vigente":
            raise ValueError(f"Hay un pasaje con estado inválido en {ruta.name}.")

        asiento = pasaje.get("asiento")
        if type(asiento) is not int or not 1 <= asiento <= bus["capacidad"]:
            raise ValueError(f"Hay un asiento fuera de rango en {ruta.name}.")

        try:
            tramo_vendido = posiciones_del_tramo(
                viaje, ciudades, pasaje.get("id_origen"), pasaje.get("id_destino")
            )
        except ValueError as error:
            raise ValueError(f"Revisa el tramo de un pasaje en {ruta.name}. {error}") from error

        desde, hasta = sorted(tramo_vendido)
        # Si uno baja justo donde sube el otro, no comparten ningún segmento.
        if inicio < hasta and desde < fin:
            ocupados.add(asiento)

    asientos = range(1, bus["capacidad"] + 1)
    disponibles = [asiento for asiento in asientos if asiento not in ocupados]
    return disponibles, sorted(ocupados)
