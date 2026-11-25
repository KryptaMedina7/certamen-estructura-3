# RutaSur Transportes

Certamen 3 de Estructuras de Datos de la UTFSM, por Benjamín Petit-Laurent.

La idea es hacer un programa de consola en Python para vender pasajes de bus entre Concepción y Santiago. Como hay paradas intermedias, un asiento se puede vender por tramos. Por ejemplo, si una persona viaja de Concepción a Chillán, otra puede subir en Chillán y usar ese mismo asiento hasta Talca.

## Ejecutar el programa

El proyecto usa Python 3.11 o superior. La primera vez, abre PowerShell en esta carpeta y prepara el entorno.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Para abrir el menú, ejecuta este comando.

```powershell
.\.venv\Scripts\python.exe main.py
```

## Consultar las ciudades

La opción `1` muestra las seis ciudades en orden, desde Concepción (posición 0) hasta Santiago (posición 5). Con `0` se cierra el programa.

Al abrir el menú por primera vez, el programa crea la carpeta `datos/` con cinco archivos JSON. El de ciudades trae el recorrido. Los de clientes, buses, viajes y pasajes empiezan vacíos.

## Clientes

Entra a `2. Clientes` y elige `1` para registrar. El programa pide RUT, nombres, ambos apellidos y un contacto. Al guardar en `clientes.json`, muestra el ID asignado. Puedes escribir el RUT con o sin puntos y guion. El programa verifica el dígito final y avisa si ese RUT ya está registrado.

En ese mismo menú, elige `2` para buscar por RUT o `3` para buscar por ID. La búsqueda secuencial revisa los clientes uno por uno hasta encontrar la coincidencia o llegar al final de la lista.

Con `4. Listar clientes` puedes ver el ID, RUT, nombre completo y contacto de todos los clientes en el orden en que están guardados. Si todavía no hay clientes, aparece un aviso. Con `0` vuelves al menú principal.

## Buses

En `3. Buses`, elige `1` para registrar la patente, la cantidad de asientos y el estado del bus (`disponible` o `no disponible`). La capacidad debe ser un entero mayor que cero. Al comparar patentes se ignoran los espacios, los guiones y las diferencias entre mayúsculas y minúsculas.

Al guardar, el programa muestra el ID asignado. Elige `2` para listar los buses o `3` para consultar uno por ID. Los datos quedan en `buses.json` para la próxima vez que abras el programa.

## Pruebas

```powershell
.\.venv\Scripts\python.exe pruebas.py
```

Las pruebas usan carpetas temporales. Además de la carga de archivos, comprueban el registro, las dos formas de buscar, el listado vacío o con varios clientes y el rechazo de RUT repetidos o datos incompletos.

Para los buses se comprueban el listado vacío y con varios registros, la consulta por ID y el rechazo de patentes repetidas, capacidades inválidas y estados desconocidos.
