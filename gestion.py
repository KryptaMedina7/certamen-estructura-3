import re
from pathlib import Path

from algoritmos import buscar_secuencial
from archivos import CARPETA_DATOS, guardar_registros, leer_registros, turno_escritura


ARCHIVO_CLIENTES = CARPETA_DATOS / "clientes.json"
CAMPOS_TEXTO = ("nombres", "apellido_paterno", "apellido_materno", "contacto")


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

        mayor_id = max((cliente["id_cliente"] for cliente in clientes), default=0)
        nuevo["id_cliente"] = mayor_id + 1
        clientes.append(nuevo)
        guardar_registros(ruta, clientes)

    return nuevo


def buscar_cliente(campo: str, consulta: str, ruta: Path = ARCHIVO_CLIENTES) -> dict | None:
    if campo == "rut":
        valor = normalizar_rut(consulta)
    elif campo == "id_cliente":
        texto = consulta.strip()
        if not re.fullmatch(r"[0-9]+", texto) or int(texto) < 1:
            raise ValueError("El ID debe ser un entero positivo.")
        valor = int(texto)
    else:
        raise ValueError("Elige buscar por RUT o por ID.")

    return buscar_secuencial(leer_clientes(ruta), campo, valor)
