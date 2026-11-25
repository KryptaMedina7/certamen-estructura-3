from colorama import Fore, init

from archivos import cargar_datos


def mostrar_ciudades(ciudades: list[dict]) -> None:
    print(Fore.CYAN + "\nCiudades del recorrido")
    print(Fore.CYAN + "Posición  Ciudad")

    for ciudad in ciudades:
        print(f"{ciudad['posicion']:>4}      {ciudad['nombre']}")


def menu(ciudades: list[dict]) -> None:
    while True:
        print(Fore.CYAN + "\nRutaSur Transportes")
        print("1. Consultar ciudades")
        print("0. Salir")

        opcion = input("Elige una opción: ").strip()

        if opcion == "1":
            mostrar_ciudades(ciudades)

        elif opcion == "0":
            print(Fore.GREEN + "Programa cerrado.")
            return

        else:
            print(Fore.YELLOW + "Opción inválida. Escribe 1 o 0.")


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
