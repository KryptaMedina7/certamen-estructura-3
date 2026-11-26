import re
from pathlib import Path

from algoritmos import buscar_secuencial
from archivos import CARPETA_DATOS, guardar_registros, leer_registros, turno_escritura


ARCHIVO_CLIENTES = CARPETA_DATOS / "clientes.json"
ARCHIVO_BUSES = CARPETA_DATOS / "buses.json"
CAMPOS_TEXTO = ("nombres", "apellido_paterno", "apellido_materno", "contacto")


def entero_positivo(valor: str | int, campo: str) -> int:
    if isinstance(valor, str) and re.fullmatch(r"[0-9]+", valor.strip()):
        valor = int(valor.strip())

    if type(valor) is not int or valor < 1:
        raise ValueError(f"{campo} debe ser un entero positivo.")

    return valor


def siguiente_id(registros: list[dict], campo: str) -> int:
    return max((registro[campo] for registro in registros), default=0) + 1


def normalizar_rut(rut: str) -> str:
    rut = rut.strip().upper()
    digito = rut[-1:]
    cuerpo = rut[:-1].removesuffix("-")

    if "." in cuerpo and not re.fullmatch(r"[0-9]{1,3}(\.[0-9]{3}){1,2}", cuerpo):
        raise ValueError("Revisa los puntos del RUT.")

    cuerpo = cuerpo.replace(".", "")
    if not re.fullmatch(r"[0-9]{1,8}", cuerpo) or int(cuerpo) == 0:
        raise ValueError("El RUT necesita un número de hasta ocho cifras y su dígito verificador.")

    # Los factores van de 2 a 7 y se aplican desde la derecha.
    suma = 0
    factor = 2
    for cifra in reversed(cuerpo):
        suma += int(cifra) * factor
        factor = 2 if factor == 7 else factor + 1

    resultado = 11 - suma % 11
    if resultado == 11:
        esperado = "0"
    elif resultado == 10:
        esperado = "K"
    else:
        esperado = str(resultado)

    if digito != esperado:
        raise ValueError("El dígito verificador del RUT no coincide.")

    return f"{int(cuerpo)}-{esperado}"


def preparar_cliente(datos: dict) -> dict:
    rut = datos.get("rut")
    if not isinstance(rut, str) or not rut.strip():
        raise ValueError("Falta el RUT del cliente.")

    cliente = {"rut": normalizar_rut(rut)}
    for campo in CAMPOS_TEXTO:
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"Completa el campo {campo.replace('_', ' ')}.")

        cliente[campo] = " ".join(valor.split())

    return cliente


def leer_clientes(ruta: Path = ARCHIVO_CLIENTES) -> list[dict]:
    clientes = leer_registros(ruta) or []
    ids = set()
    ruts = set()

    for cliente in clientes:
        identificador = cliente.get("id_cliente")
        if type(identificador) is not int or identificador < 1 or identificador in ids:
            raise ValueError(f"Hay un ID de cliente inválido o repetido en {ruta.name}.")

        try:
            cliente.update(preparar_cliente(cliente))
        except ValueError as error:
            raise ValueError(f"Revisa el cliente {identificador} en {ruta.name}. {error}") from error

        if cliente["rut"] in ruts:
            raise ValueError(f"Hay un RUT repetido en {ruta.name}.")

        ids.add(identificador)
        ruts.add(cliente["rut"])

    return clientes


def registrar_cliente(datos: dict, ruta: Path = ARCHIVO_CLIENTES) -> dict:
    nuevo = preparar_cliente(datos)

    with turno_escritura(ruta.parent):
        clientes = leer_clientes(ruta)
        if buscar_secuencial(clientes, "rut", nuevo["rut"]) is not None:
            raise ValueError("Ya hay un cliente registrado con ese RUT.")

        nuevo["id_cliente"] = siguiente_id(clientes, "id_cliente")
        clientes.append(nuevo)
        guardar_registros(ruta, clientes)

    return nuevo


def buscar_cliente(campo: str, consulta: str, ruta: Path = ARCHIVO_CLIENTES) -> dict | None:
    if campo == "rut":
        valor = normalizar_rut(consulta)
    elif campo == "id_cliente":
        valor = entero_positivo(consulta, "El ID")
    else:
        raise ValueError("Elige buscar por RUT o por ID.")

    return buscar_secuencial(leer_clientes(ruta), campo, valor)


def preparar_bus(datos: dict) -> dict:
    patente = datos.get("patente")
    if not isinstance(patente, str) or not patente.isascii():
        raise ValueError("Revisa la patente del bus.")

    # AB-CD 12 y abcd12 corresponden al mismo bus.
    patente = re.sub(r"[\s-]", "", patente).upper()
    if not re.fullmatch(r"[A-Z0-9]+", patente):
        raise ValueError("La patente debe contener letras o números.")

    capacidad = entero_positivo(datos.get("capacidad"), "La capacidad")
    estado = datos.get("estado")
    if isinstance(estado, str):
        estado = "_".join(estado.lower().split())
    if estado not in ("disponible", "no_disponible"):
        raise ValueError("El estado debe ser disponible o no disponible.")

    return {"patente": patente, "capacidad": capacidad, "estado": estado}


def leer_buses(ruta: Path = ARCHIVO_BUSES) -> list[dict]:
    buses = leer_registros(ruta) or []
    ids = set()
    patentes = set()

    for bus in buses:
        identificador = bus.get("id_bus")
        if type(identificador) is not int or identificador < 1 or identificador in ids:
            raise ValueError(f"Hay un ID de bus inválido o repetido en {ruta.name}.")

        try:
            bus.update(preparar_bus(bus))
        except ValueError as error:
            raise ValueError(f"Revisa el bus {identificador} en {ruta.name}. {error}") from error

        if bus["patente"] in patentes:
            raise ValueError(f"Hay una patente repetida en {ruta.name}.")

        ids.add(identificador)
        patentes.add(bus["patente"])

    return buses


def registrar_bus(datos: dict, ruta: Path = ARCHIVO_BUSES) -> dict:
    nuevo = preparar_bus(datos)

    with turno_escritura(ruta.parent):
        buses = leer_buses(ruta)
        if buscar_secuencial(buses, "patente", nuevo["patente"]) is not None:
            raise ValueError("Ya hay un bus registrado con esa patente.")

        nuevo["id_bus"] = siguiente_id(buses, "id_bus")
        buses.append(nuevo)
        guardar_registros(ruta, buses)

    return nuevo


def buscar_bus(consulta: str, ruta: Path = ARCHIVO_BUSES) -> dict | None:
    identificador = entero_positivo(consulta, "El ID")
    return buscar_secuencial(leer_buses(ruta), "id_bus", identificador)
