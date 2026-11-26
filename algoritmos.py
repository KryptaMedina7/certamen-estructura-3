from unicodedata import normalize


VOCALES_SIN_TILDE = str.maketrans("áéíóúü", "aeiouu")


def buscar_secuencial(registros: list[dict], campo: str, valor: str | int) -> dict | None:
    for registro in registros:
        if registro[campo] == valor:
            return registro

    return None


def texto_alfabetico(texto: str) -> str:
    texto = normalize("NFC", texto.casefold()).translate(VOCALES_SIN_TILDE)
    # Con estas dos claves, cualquier apellido con n precede a uno con ñ en esa posición.
    return texto.replace("n", "n0").replace("ñ", "n1")


def clave_pasajero(fila: dict, criterio: str) -> tuple:
    paterno = texto_alfabetico(fila["apellido_paterno"])
    materno = texto_alfabetico(fila["apellido_materno"])
    nombres = texto_alfabetico(fila["nombres"])
    asiento = fila["asiento"]
    pasaje = fila["id_pasaje"]

    if criterio == "apellido":
        return paterno, materno, nombres, asiento, pasaje
    if criterio == "nombres":
        return nombres, paterno, materno, asiento, pasaje
    return asiento, paterno, materno, nombres, pasaje


def ordenar_nomina_burbuja(filas: list[dict], criterio: str) -> list[dict]:
    if criterio not in ("apellido", "nombres", "asiento"):
        raise ValueError("Elige ordenar por apellido, nombres o asiento.")

    pares = [(clave_pasajero(fila, criterio), fila) for fila in filas]
    for fin in range(len(pares) - 1, 0, -1):
        hubo_cambio = False
        for i in range(fin):
            if pares[i][0] > pares[i + 1][0]:
                pares[i], pares[i + 1] = pares[i + 1], pares[i]
                hubo_cambio = True

        if not hubo_cambio:
            break

    return [fila for clave, fila in pares]
