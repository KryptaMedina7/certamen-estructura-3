import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile


CARPETA_DATOS = Path(__file__).resolve().parent / "datos"
RUTA = ("Concepción", "Chillán", "Linares", "Talca", "Rancagua", "Santiago")
ENTIDADES = ("ciudades", "clientes", "buses", "viajes", "pasajes")


def ciudades_iniciales() -> list[dict]:
    ciudades = []

    # Concepción ocupa la posición 0 en la ruta. Los ID parten en 1.
    for posicion, nombre in enumerate(RUTA):
        ciudad = {
            "id_ciudad": posicion + 1,
            "nombre": nombre,
            "posicion": posicion,
        }
        ciudades.append(ciudad)

    return ciudades


def leer_registros(ruta: Path) -> list[dict] | None:
    try:
        contenido = ruta.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return None
    except UnicodeDecodeError as error:
        raise ValueError(f"Revisa la codificación de {ruta.name}. Se espera UTF-8.") from error

    if not contenido.strip():
        return None

    try:
        registros = json.loads(contenido)
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON inválido en {ruta.name}, línea {error.lineno}.") from error

    if not isinstance(registros, list) or not all(isinstance(fila, dict) for fila in registros):
        raise ValueError(f"{ruta.name} debe contener una lista de registros.")

    return registros


def guardar_registros(ruta: Path, registros: list[dict]) -> None:
    # Si falla la escritura, todavía queda el JSON anterior.
    archivo = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=ruta.parent, delete=False
    )
    temporal = Path(archivo.name)

    try:
        with archivo:
            json.dump(registros, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")

        temporal.replace(ruta)
    finally:
        temporal.unlink(missing_ok=True)


@contextmanager
def turno_escritura(carpeta: Path) -> Iterator[None]:
    # Dos ventanas podrían calcular el mismo ID si ambas leen antes de guardar.
    with (carpeta / ".escritura.lock").open("a+b") as turno:
        try:
            if os.name == "nt":
                import msvcrt

                turno.seek(0)
                msvcrt.locking(turno.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(turno, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (PermissionError, BlockingIOError) as error:
            raise ValueError("Hay otra escritura en curso. Vuelve a intentarlo.") from error

        yield
        # Al cerrar el archivo, el sistema libera el turno.


def revisar_ciudades(ciudades: list[dict]) -> list[dict]:
    if len(ciudades) != len(RUTA):
        raise ValueError("ciudades.json debe contener las seis ciudades del recorrido.")

    por_posicion = {}
    ids = set()

    for ciudad in ciudades:
        posicion = ciudad.get("posicion")
        identificador = ciudad.get("id_ciudad")

        if (
            type(posicion) is not int
            or not 0 <= posicion < len(RUTA)
            or posicion in por_posicion
        ):
            raise ValueError("Hay una posición inválida o repetida en ciudades.json.")

        if type(identificador) is not int or identificador < 1 or identificador in ids:
            raise ValueError("Hay un ID de ciudad inválido o repetido en ciudades.json.")

        if ciudad.get("nombre") != RUTA[posicion]:
            raise ValueError(f"La posición {posicion} en ciudades.json corresponde a {RUTA[posicion]}.")

        por_posicion[posicion] = ciudad
        ids.add(identificador)

    # Las ciudades se muestran de sur a norte aunque el archivo venga en otro orden.
    return [por_posicion[posicion] for posicion in range(len(RUTA))]


def cargar_datos(carpeta: Path = CARPETA_DATOS) -> dict[str, list[dict]]:
    carpeta.mkdir(parents=True, exist_ok=True)
    datos = {}

    for entidad in ENTIDADES:
        ruta = carpeta / f"{entidad}.json"
        registros = leer_registros(ruta)

        if registros is None or (entidad == "ciudades" and not registros):
            with turno_escritura(carpeta):
                registros = leer_registros(ruta)
                if not registros:
                    registros = ciudades_iniciales() if entidad == "ciudades" else []
                    guardar_registros(ruta, registros)

        if entidad == "ciudades":
            registros = revisar_ciudades(registros)

        datos[entidad] = registros

    return datos
