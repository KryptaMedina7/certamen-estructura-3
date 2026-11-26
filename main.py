from colorama import Fore, init

from algoritmos import buscar_secuencial, ordenar_nomina_burbuja
from archivos import cargar_datos
from gestion import buscar_bus, leer_buses, registrar_bus
from gestion import buscar_cliente, entero_positivo, leer_clientes, registrar_cliente
from pasajes import anular_pasaje, buscar_pasaje_vigente, leer_pasajes, nomina_por_viaje
from pasajes import disponibilidad_por_tramo, reporte_por_viaje, validar_asiento, vender_pasaje
from viajes import calcular_tarifa, cargar_agenda, programar_viaje


def mostrar_ciudades(ciudades: list[dict]) -> None:
    print(Fore.CYAN + "\nCiudades del recorrido")
    print(Fore.CYAN + "Posición  Ciudad")

    for ciudad in ciudades:
        print(f"{ciudad['posicion']:>4}      {ciudad['nombre']}")


def mostrar_cliente(cliente: dict) -> None:
    print(f"ID: {cliente['id_cliente']}   RUT: {cliente['rut']}")
    print(f"Nombre: {cliente['nombres']} {cliente['apellido_paterno']} {cliente['apellido_materno']}")
    print(f"Contacto: {cliente['contacto']}")


def mostrar_listado_clientes(clientes: list[dict]) -> None:
    print(Fore.CYAN + "\nListado de clientes")

    if not clientes:
        print(Fore.YELLOW + "Todavía no hay clientes registrados.")
        return

    for cliente in clientes:
        print()
        mostrar_cliente(cliente)


def menu_clientes() -> None:
    while True:
        print(Fore.CYAN + "\nClientes")
        print("1. Registrar cliente")
        print("2. Buscar por RUT")
        print("3. Buscar por ID")
        print("4. Listar clientes")
        print("0. Volver")

        opcion = input("Elige una opción: ").strip()
        if opcion == "0":
            return

        try:
            if opcion == "1":
                datos = {
                    "rut": input("RUT: "),
                    "nombres": input("Nombres: "),
                    "apellido_paterno": input("Apellido paterno: "),
                    "apellido_materno": input("Apellido materno: "),
                    "contacto": input("Contacto: "),
                }
                cliente = registrar_cliente(datos)
                print(Fore.GREEN + f"Cliente registrado con ID {cliente['id_cliente']}.")

            elif opcion in ("2", "3"):
                if opcion == "2":
                    cliente = buscar_cliente("rut", input("RUT a buscar: "))
                else:
                    cliente = buscar_cliente("id_cliente", input("ID a buscar: "))

                if cliente is None:
                    print(Fore.YELLOW + "No se encontró un cliente con ese dato.")
                else:
                    print(Fore.CYAN + "\nCliente encontrado")
                    mostrar_cliente(cliente)

            elif opcion == "4":
                mostrar_listado_clientes(leer_clientes())

            else:
                print(Fore.YELLOW + "Opción inválida. Escribe 1, 2, 3, 4 o 0.")

        except (ValueError, OSError) as error:
            print(Fore.RED + f"No se pudo completar la operación. {error}")


def mostrar_bus(bus: dict) -> None:
    estado = bus["estado"].replace("_", " ")
    print(f"ID: {bus['id_bus']}   Patente: {bus['patente']}")
    print(f"Capacidad: {bus['capacidad']}   Estado: {estado}")


def menu_buses() -> None:
    while True:
        print(Fore.CYAN + "\nBuses")
        print("1. Registrar bus")
        print("2. Listar buses")
        print("3. Consultar bus por ID")
        print("0. Volver")

        opcion = input("Elige una opción: ").strip()
        if opcion == "0":
            return

        try:
            if opcion == "1":
                datos = {
                    "patente": input("Patente: "),
                    "capacidad": input("Capacidad de asientos: "),
                    "estado": input("Estado (disponible o no disponible): "),
                }
                bus = registrar_bus(datos)
                print(Fore.GREEN + f"Bus registrado con ID {bus['id_bus']}.")

            elif opcion == "2":
                buses = leer_buses()
                print(Fore.CYAN + "\nListado de buses")
                if not buses:
                    print(Fore.YELLOW + "Todavía no hay buses registrados.")
                for bus in buses:
                    print()
                    mostrar_bus(bus)

            elif opcion == "3":
                bus = buscar_bus(input("ID del bus: "))
                if bus is None:
                    print(Fore.YELLOW + "No se encontró un bus con ese ID.")
                else:
                    print(Fore.CYAN + "\nBus encontrado")
                    mostrar_bus(bus)

            else:
                print(Fore.YELLOW + "Opción inválida. Escribe 1, 2, 3 o 0.")

        except (ValueError, OSError) as error:
            print(Fore.RED + f"No se pudo completar la operación. {error}")


def solicitar_viaje(agenda: dict[str, list[dict]]) -> None:
    disponibles = [bus for bus in agenda["buses"] if bus["estado"] == "disponible"]
    if not disponibles:
        print(Fore.YELLOW + "No hay buses disponibles para programar un viaje.")
        return

    print(Fore.CYAN + "Buses disponibles")
    for bus in disponibles:
        print(f"{bus['id_bus']}. {bus['patente']}")

    id_bus = input("ID del bus: ").strip()
    fecha = input("Fecha (AAAA-MM-DD): ").strip()
    hora = input("Hora (HH:MM): ").strip()

    origen = agenda["ciudades"][0]
    destino = agenda["ciudades"][-1]
    print(f"1. {origen['nombre']} a {destino['nombre']}")
    print(f"2. {destino['nombre']} a {origen['nombre']}")
    sentido = input("Sentido del viaje: ").strip()
    if sentido == "2":
        origen, destino = destino, origen
    elif sentido != "1":
        raise ValueError("Elige el sentido 1 o 2.")

    tarifa = input("Tarifa base en pesos (Enter para 10000): ").strip() or "10000"
    nuevo = programar_viaje({
        "id_bus": id_bus, "fecha": fecha, "hora": hora,
        "id_origen": origen["id_ciudad"], "id_destino": destino["id_ciudad"], "tarifa_base": tarifa,
    })
    print(Fore.GREEN + f"Viaje programado con ID {nuevo['id_viaje']}.")


def mostrar_viaje(viaje: dict, agenda: dict[str, list[dict]]) -> None:
    bus = buscar_secuencial(agenda["buses"], "id_bus", viaje["id_bus"])
    origen = buscar_secuencial(agenda["ciudades"], "id_ciudad", viaje["id_origen"])
    destino = buscar_secuencial(agenda["ciudades"], "id_ciudad", viaje["id_destino"])

    print(f"Viaje {viaje['id_viaje']}: {origen['nombre']} a {destino['nombre']}")
    print(f"Salida: {viaje['fecha']} {viaje['hora']}   Bus: {bus['patente']} (ID {bus['id_bus']})")
    print(f"Tarifa base: ${viaje['tarifa_base']}")


def pedir_tramo(viaje: dict, ciudades: list[dict]) -> tuple[str, str]:
    print(Fore.CYAN + "\nCiudades en el sentido del viaje")
    if viaje["id_origen"] != ciudades[0]["id_ciudad"]:
        ciudades = ciudades[::-1]

    for ciudad in ciudades:
        print(f"ID {ciudad['id_ciudad']}: {ciudad['nombre']}")

    embarque = input("ID de la ciudad de embarque: ")
    bajada = input("ID de la ciudad de bajada: ")
    return embarque, bajada


def consultar_tarifa(viaje: dict, ciudades: list[dict]) -> None:
    embarque, bajada = pedir_tramo(viaje, ciudades)
    valor = calcular_tarifa(viaje, ciudades, embarque, bajada)
    print(Fore.GREEN + f"Tarifa del tramo: ${valor}")


def mostrar_asientos(disponibles: list[int], ocupados: list[int]) -> None:
    print(Fore.CYAN + "\nAsientos para el tramo elegido")
    for titulo, asientos in (("Disponibles", disponibles), ("Ocupados", ocupados)):
        numeros = ", ".join(str(asiento) for asiento in asientos) or "ninguno"
        print(f"{titulo} ({len(asientos)}): {numeros}")


def consultar_asientos(viaje: dict, agenda: dict[str, list[dict]]) -> None:
    embarque, bajada = pedir_tramo(viaje, agenda["ciudades"])
    disponibles, ocupados = disponibilidad_por_tramo(viaje, agenda, embarque, bajada)
    mostrar_asientos(disponibles, ocupados)


def solicitar_venta(viaje: dict, agenda: dict[str, list[dict]]) -> None:
    clientes = leer_clientes()
    if not clientes:
        print(Fore.YELLOW + "Primero registra un cliente en el menú Clientes.")
        return

    print(Fore.CYAN + "Clientes registrados")
    for cliente in clientes:
        apellidos = f"{cliente['apellido_paterno']} {cliente['apellido_materno']}"
        print(f"{cliente['id_cliente']}. {cliente['nombres']} {apellidos}")
    id_cliente = entero_positivo(input("ID del cliente: "), "El ID del cliente")
    if buscar_secuencial(clientes, "id_cliente", id_cliente) is None:
        raise ValueError("No existe un cliente con ese ID.")

    ciudades = agenda["ciudades"]
    embarque, bajada = pedir_tramo(viaje, ciudades)
    disponibles, ocupados = disponibilidad_por_tramo(viaje, agenda, embarque, bajada)
    mostrar_asientos(disponibles, ocupados)
    if not disponibles:
        print(Fore.YELLOW + "No quedan asientos libres para todo el tramo.")
        return

    asiento = validar_asiento(input("Elige el número de asiento: "), disponibles, ocupados)
    valor = calcular_tarifa(viaje, ciudades, embarque, bajada)
    nombres = {ciudad["id_ciudad"]: ciudad["nombre"] for ciudad in ciudades}
    print(f"{nombres[int(embarque)]} a {nombres[int(bajada)]} | Asiento {asiento} | Total: ${valor}")
    confirma = input("¿Confirmar la venta? (s/n): ").strip().lower()
    if confirma not in ("s", "sí", "si"):
        print(Fore.YELLOW + "Venta cancelada.")
        return

    pasaje = vender_pasaje({
        "id_cliente": id_cliente, "id_viaje": viaje["id_viaje"],
        "id_origen": embarque, "id_destino": bajada, "asiento": asiento,
    })
    print(Fore.GREEN + f"Venta guardada. Pasaje {pasaje['id_pasaje']}, asiento {asiento}, valor ${pasaje['valor']}.")


def solicitar_anulacion(ciudades: list[dict]) -> None:
    pasajes = leer_pasajes()
    if not pasajes:
        print(Fore.YELLOW + "Todavía no hay pasajes registrados.")
        return

    numero = input("Número del pasaje que quieres anular: ")
    pasaje = buscar_pasaje_vigente(pasajes, numero)
    origen = buscar_secuencial(ciudades, "id_ciudad", pasaje.get("id_origen"))
    destino = buscar_secuencial(ciudades, "id_ciudad", pasaje.get("id_destino"))
    if origen is None or destino is None:
        raise ValueError("Revisa las ciudades del pasaje en pasajes.json.")

    print(f"Pasaje {pasaje['id_pasaje']} | Viaje {pasaje.get('id_viaje')} | Asiento {pasaje.get('asiento')}")
    print(f"{origen['nombre']} a {destino['nombre']}")
    confirma = input("¿Confirmar la anulación? (s/n): ").strip().lower()
    if confirma not in ("s", "sí", "si"):
        print(Fore.YELLOW + "Anulación cancelada.")
        return

    anular_pasaje(pasaje["id_pasaje"])
    print(Fore.GREEN + f"Pasaje {pasaje['id_pasaje']} anulado.")


def mostrar_reporte_viaje(viaje: dict, ciudades: list[dict]) -> None:
    pasajes, recaudacion = reporte_por_viaje(viaje["id_viaje"])
    nombres = {ciudad["id_ciudad"]: ciudad["nombre"] for ciudad in ciudades}

    print(Fore.CYAN + f"\nPasajes del viaje {viaje['id_viaje']}")
    if not pasajes:
        print("Este viaje todavía no tiene pasajes.")

    for pasaje in pasajes:
        numero = pasaje["id_pasaje"]
        origen = nombres.get(entero_positivo(pasaje.get("id_origen"), "El ID de origen"))
        destino = nombres.get(entero_positivo(pasaje.get("id_destino"), "El ID de destino"))
        if origen is None or destino is None:
            raise ValueError(f"Revisa las ciudades del pasaje {numero} en pasajes.json.")

        cliente = entero_positivo(pasaje.get("id_cliente"), "El ID del cliente")
        asiento = entero_positivo(pasaje.get("asiento"), "El asiento")
        print(f"Pasaje {numero} | {pasaje['estado']} | Cliente {cliente} | Asiento {asiento} | "
              f"{origen} a {destino} | ${pasaje['valor']}")

    print(Fore.GREEN + f"Recaudación vigente: ${recaudacion}")


def mostrar_nomina(viaje: dict, ciudades: list[dict]) -> None:
    filas = nomina_por_viaje(viaje, ciudades)
    print(Fore.CYAN + f"\nNómina de pasajeros del viaje {viaje['id_viaje']}")
    if not filas:
        print(Fore.YELLOW + "Este viaje no tiene pasajes vigentes.")
        return

    print("1. Apellido paterno")
    print("2. Nombres")
    print("3. Número de asiento")
    print("0. Volver")
    opcion = input("Ordenar por: ").strip()
    if opcion == "0":
        return
    criterios = {"1": "apellido", "2": "nombres", "3": "asiento"}
    if opcion not in criterios:
        raise ValueError("Elige 1, 2, 3 o 0 para volver.")

    print(Fore.CYAN + "Asiento | Apellido paterno | Apellido materno | Nombres | Embarque | Destino")
    for fila in ordenar_nomina_burbuja(filas, criterios[opcion]):
        print(f"{fila['asiento']} | {fila['apellido_paterno']} | {fila['apellido_materno']} | "
              f"{fila['nombres']} | {fila['embarque']} | {fila['destino']}")


def menu_viajes() -> None:
    while True:
        print(Fore.CYAN + "\nViajes")
        print("1. Programar viaje")
        print("2. Listar viajes")
        print("3. Consultar viaje por ID")
        print("4. Consultar tarifa por tramo")
        print("5. Consultar asientos por tramo")
        print("6. Vender pasaje")
        print("7. Anular pasaje")
        print("8. Reporte de pasajes y recaudación")
        print("9. Nómina de pasajeros")
        print("0. Volver")

        opcion = input("Elige una opción: ").strip()
        if opcion == "0":
            return
        if opcion not in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            print(Fore.YELLOW + "Opción inválida. Escribe un número del 0 al 9.")
            continue

        try:
            agenda = cargar_agenda()
            if opcion == "1":
                solicitar_viaje(agenda)

            elif opcion == "2":
                print(Fore.CYAN + "\nViajes programados")
                if not agenda["viajes"]:
                    print(Fore.YELLOW + "Todavía no hay viajes programados.")
                for viaje in agenda["viajes"]:
                    mostrar_viaje(viaje, agenda)

            elif opcion == "7":
                solicitar_anulacion(agenda["ciudades"])

            else:
                if opcion in ("4", "5", "6", "8", "9") and not agenda["viajes"]:
                    print(Fore.YELLOW + "Todavía no hay viajes programados.")
                    continue

                if opcion in ("6", "8", "9"):
                    print(Fore.CYAN + "Viajes programados")
                    for viaje in agenda["viajes"]:
                        mostrar_viaje(viaje, agenda)

                identificador = entero_positivo(input("ID del viaje: "), "El ID")
                viaje = buscar_secuencial(agenda["viajes"], "id_viaje", identificador)
                if viaje is None:
                    print(Fore.YELLOW + "No se encontró un viaje con ese ID.")
                else:
                    mostrar_viaje(viaje, agenda)
                    if opcion == "4":
                        consultar_tarifa(viaje, agenda["ciudades"])
                    elif opcion == "5":
                        consultar_asientos(viaje, agenda)
                    elif opcion == "6":
                        solicitar_venta(viaje, agenda)
                    elif opcion == "8":
                        mostrar_reporte_viaje(viaje, agenda["ciudades"])
                    elif opcion == "9":
                        mostrar_nomina(viaje, agenda["ciudades"])

        except (ValueError, OSError) as error:
            print(Fore.RED + f"No se pudo completar la operación. {error}")


def menu(ciudades: list[dict]) -> None:
    while True:
        print(Fore.CYAN + "\nRutaSur Transportes")
        print("1. Consultar ciudades")
        print("2. Clientes")
        print("3. Buses")
        print("4. Viajes")
        print("0. Salir")

        opcion = input("Elige una opción: ").strip()

        if opcion == "1":
            mostrar_ciudades(ciudades)

        elif opcion == "2":
            menu_clientes()

        elif opcion == "3":
            menu_buses()

        elif opcion == "4":
            menu_viajes()

        elif opcion == "0":
            print(Fore.GREEN + "Programa cerrado.")
            return

        else:
            print(Fore.YELLOW + "Opción inválida. Escribe 1, 2, 3, 4 o 0.")


def main() -> int:
    init(autoreset=True)

    try:
        datos = cargar_datos()
    except (OSError, ValueError) as error:
        # Si un archivo no se puede leer, conviene revisarlo antes de abrir el menú.
        print(Fore.RED + f"No se pudieron cargar los datos. {error}")
        return 1

    try:
        menu(datos["ciudades"])
    except (EOFError, KeyboardInterrupt):
        print("\nPrograma cerrado.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
