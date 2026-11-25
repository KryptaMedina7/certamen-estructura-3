from colorama import Fore, init

from archivos import cargar_datos
from gestion import buscar_bus, leer_buses, registrar_bus
from gestion import buscar_cliente, leer_clientes, registrar_cliente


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


def menu(ciudades: list[dict]) -> None:
    while True:
        print(Fore.CYAN + "\nRutaSur Transportes")
        print("1. Consultar ciudades")
        print("2. Clientes")
        print("3. Buses")
        print("0. Salir")

        opcion = input("Elige una opción: ").strip()

        if opcion == "1":
            mostrar_ciudades(ciudades)

        elif opcion == "2":
            menu_clientes()

        elif opcion == "3":
            menu_buses()

        elif opcion == "0":
            print(Fore.GREEN + "Programa cerrado.")
            return

        else:
            print(Fore.YELLOW + "Opción inválida. Escribe 1, 2, 3 o 0.")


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
