def buscar_secuencial(registros: list[dict], campo: str, valor: str | int) -> dict | None:
    for registro in registros:
        if registro[campo] == valor:
            return registro

    return None
