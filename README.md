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

## Probar con datos de ejemplo

La carpeta `datos_demo/` trae seis clientes ficticios, dos buses y dos viajes con pasajes. En una copia nueva del proyecto, prepara el entorno y ejecuta estos comandos antes de abrir el menú por primera vez. Así el programa trabaja sobre una copia de los ejemplos en `datos/`.

```powershell
Copy-Item -LiteralPath .\datos_demo -Destination .\datos -Recurse
.\.venv\Scripts\python.exe main.py
```

En `4. Viajes`, abre el reporte con `8` y elige el viaje `1`. El pasaje 2 de Chillán a Talca aparece anulado y la recaudación es de $32.000. En la opción `5` puedes comprobar que el asiento 12 está libre de Chillán a Talca y ocupado de Concepción a Chillán y de Talca a Santiago. En el viaje `2`, la nómina por asiento muestra a dos pasajeros distintos en el asiento 2.

## Clientes

Entra a `2. Clientes` y elige `1` para registrar. El programa pide RUT, nombres, ambos apellidos y un contacto. Al guardar en `clientes.json`, muestra el ID asignado. Puedes escribir el RUT con o sin puntos y guion. El programa verifica el dígito final y avisa si ese RUT ya está registrado.

En ese mismo menú, elige `2` para buscar por RUT o `3` para buscar por ID. La búsqueda secuencial revisa los clientes uno por uno hasta encontrar la coincidencia o llegar al final de la lista.

Con `4. Listar clientes` puedes ver el ID, RUT, nombre completo y contacto de todos los clientes en el orden en que están guardados. Si todavía no hay clientes, aparece un aviso. Con `0` vuelves al menú principal.

## Buses

En `3. Buses`, elige `1` para registrar la patente, la cantidad de asientos y el estado del bus (`disponible` o `no disponible`). La capacidad debe ser un entero mayor que cero. Al comparar patentes se ignoran los espacios, los guiones y las diferencias entre mayúsculas y minúsculas.

Al guardar, el programa muestra el ID asignado. Elige `2` para listar los buses o `3` para consultar uno por ID. Los datos quedan en `buses.json` para la próxima vez que abras el programa.

## Viajes

En `4. Viajes`, elige `1` para programar una salida. Selecciona el ID de un bus disponible, ingresa la fecha (`AAAA-MM-DD`) y la hora (`HH:MM`), y elige el sentido: Concepción a Santiago o Santiago a Concepción. La tarifa base es el precio del recorrido completo en pesos. Puedes escribir un entero positivo o presionar Enter para usar $10.000.

Dos buses pueden salir a la misma hora. Si intentas asignar el mismo bus dos veces en la misma fecha y hora, el programa rechaza la segunda salida. El enunciado no fija una duración, así que esta comprobación cubre las salidas que coinciden exactamente.

Con `2` puedes ver los viajes programados y con `3` buscar uno por ID. En `viajes.json` se guardan los ID del bus y de ambas ciudades. Al consultar el viaje, el menú busca la patente y los nombres de las ciudades con esos ID.

Con `4. Consultar tarifa por tramo` eliges un viaje y las ciudades donde sube y baja el pasajero. El menú muestra los ID en el orden en que el bus visita las paradas. Subida y bajada deben ser distintas y seguir ese orden.

El recorrido tiene cinco segmentos. Por cada segmento que queda sin recorrer se descuenta el 10 % de la tarifa base del viaje. Por ejemplo, de Chillán a Talca se usan dos segmentos y quedan tres sin usar. Si la tarifa base es $10.000, el tramo cuesta $7.000. El precio se redondea al peso más cercano al final del cálculo y los medios pesos se redondean hacia arriba.

En `5. Consultar asientos por tramo` eliges el viaje, la ciudad de embarque y la de bajada. El menú muestra los números y las cantidades de asientos disponibles y ocupados para todo ese tramo. Si un pasajero baja en Chillán, el asiento puede volver a usarse desde Chillán.

Con `6. Vender pasaje` eliges un viaje y un cliente registrado. Indica dónde sube y baja, elige un asiento libre y revisa el precio. Al confirmar con `s`, la venta queda guardada en `pasajes.json` y aparece el número de pasaje. Con `n` puedes volver sin comprar.

En `7. Anular pasaje` ingresa el número que recibiste al comprar. Revisa el viaje, el asiento y el tramo antes de confirmar con `s`. El pasaje queda guardado como `anulado`. Si anulas Chillán–Talca y otra persona tiene ese asiento de Talca a Santiago, su pasaje sigue vigente.

Con `8. Reporte de pasajes y recaudación` eliges un viaje por su ID. Cada fila muestra el número del pasaje, su estado, el ID del cliente, el asiento, el tramo y el valor de la venta. El total suma lo que se cobró por los pasajes que siguen vigentes. Si todos están anulados o el viaje todavía no tiene ventas, el total es $0.

### Nómina de pasajeros

En `9. Nómina de pasajeros` eliges un viaje. Sale una fila por pasaje vigente, con el asiento, ambos apellidos, los nombres y las ciudades donde sube y baja esa persona. Si dos pasajeros usan el asiento 10 en tramos consecutivos, se ven las dos filas.

La nómina se ordena en memoria con Bubble Sort. En cada pasada se comparan dos filas vecinas y se intercambian si están al revés. Si una pasada termina sin intercambios, la lista ya está ordenada. Elegí este algoritmo porque en una nómina de bus es fácil seguir las comparaciones y usar el mismo procedimiento para los tres órdenes. Los JSON conservan el orden de venta.

| Orden elegido | Desempates, de izquierda a derecha |
| --- | --- |
| Apellido paterno | Apellido materno, nombres, asiento, ID de pasaje |
| Nombres | Apellido paterno, apellido materno, asiento, ID de pasaje |
| Asiento | Apellido paterno, apellido materno, nombres, ID de pasaje |

Los asientos se comparan como números. Al comparar texto se ignoran mayúsculas y tildes de las vocales, y la ñ va entre la n y la o. Los nombres se muestran tal como se registraron.

## Pruebas

```powershell
.\.venv\Scripts\python.exe pruebas.py
```

Las pruebas usan carpetas temporales. Además de la carga de archivos, comprueban el registro, las dos formas de buscar, el listado vacío o con varios clientes y el rechazo de RUT repetidos o datos incompletos.

Para los buses se comprueban el listado vacío y con varios registros, la consulta por ID y el rechazo de patentes repetidas, capacidades inválidas y estados desconocidos.

Para los viajes se prueban ambos sentidos, la lectura después de guardar, las salidas simultáneas y el rechazo de datos o asignaciones inválidas.
