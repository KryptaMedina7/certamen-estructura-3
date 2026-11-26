# Pruebas de entrega de RutaSur

El 26 de noviembre de 2026 se probó un clon nuevo de `main` descargado desde GitHub. El clon partió sin `.venv/` y sin `datos/`. Se usó Windows con PowerShell, Python 3.12.14 y Colorama 0.4.6. En este equipo se agregó la carpeta de Python al PATH de la sesión porque el comando `python` apuntaba al alias de Microsoft Store. [Versión probada, 614b10e](https://github.com/KryptaMedina7/certamen-estructura-3/commit/614b10ee57b0bec21acaade5395f8c60df64ffd3)

## Cómo repetir la prueba

Abre PowerShell en una carpeta nueva y comprueba que `python --version` muestre Python 3.11 o superior.

```powershell
git clone --branch main https://github.com/KryptaMedina7/certamen-estructura-3.git RutaSur-prueba
cd RutaSur-prueba
git switch --detach 614b10ee57b0bec21acaade5395f8c60df64ffd3
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe pruebas.py
Copy-Item -LiteralPath .\datos_demo -Destination .\datos -Recurse
.\.venv\Scripts\python.exe main.py
```

La ejecución de `pruebas.py` dentro del entorno nuevo terminó con esta salida.

```text
Ran 47 tests in 0.775s

OK
```

## Resultados desde el menú

| Caso probado | Resultado observado |
| --- | --- |
| Primer inicio en otra copia, sin la carpeta `datos/` | Se crearon los cinco JSON. Aparecieron las seis ciudades en orden y las demás listas empezaron vacías. Al dañar `pasajes.json`, el programa indicó qué archivo revisar y conservó su contenido. |
| Clientes y buses | Se rechazaron el RUT `99.000.001-8` repetido, la patente repetida `BX-TR12` y la capacidad 0. Se encontró a Ana Pérez Soto por RUT y por ID. Al registrar un cliente y un bus nuevos, se pudieron consultar con los ID 7 y 3. |
| Programación de viajes | El menú rechazó el bus 2 por estar no disponible y una segunda salida del bus 1 a la misma hora. Permitió crear el viaje 3 de regreso con el bus nuevo. Su reporte mostró $0 y su nómina estaba vacía. |
| Tarifas con base de $10.000 | Concepción–Santiago costó $10.000, Chillán–Santiago $9.000, Concepción–Talca $8.000 y Chillán–Talca $7.000. En el viaje 3, Santiago–Rancagua y Talca–Linares costaron $6.000 cada uno. Con la base de $12.000 del viaje 2, Santiago–Rancagua costó $7.200. |
| Ventas inválidas | En el viaje 1 se rechazaron Chillán–Chillán, Talca–Chillán en sentido contrario y el asiento 13 en un bus de 12. También se rechazó vender el asiento 12 de Linares a Rancagua porque ya estaba ocupado en parte del tramo. |
| Nómina del viaje 1 | Se comprobaron las filas en los tres órdenes. En el empate entre las dos Ana Pérez, Mella apareció antes que Soto. Por asiento, el 2 apareció antes del 10 y del 12. El pasaje 2 anulado quedó fuera de la nómina y siguió visible en el reporte. |

En el viaje 2, la nómina ordenada por asiento mostró estas tres filas. Bruno baja en Rancagua y Camila sube allí mismo, así que ambos pueden usar el asiento 2.

```text
Asiento | Apellido paterno | Apellido materno | Nombres | Embarque | Destino
2 | Díaz | Vera | Bruno | Santiago | Rancagua
2 | Ríos | Soto | Camila | Rancagua | Linares
10 | Pérez | Mella | Ana | Santiago | Concepción
```

## Venta, anulación y reinicio con el asiento 12

En una copia de los ejemplos, entrar a `4. Viajes` y elegir el viaje 1 para los reportes, las ventas y las consultas de asientos. Cada comprobación posterior a una venta o anulación se hizo cerrando el programa y abriéndolo de nuevo.

| Paso | Operación | Resultado observado |
| --- | --- | --- |
| 1 | Consultar el reporte con `8` y la disponibilidad con `5`. | Recaudación de $32.000. El pasaje 2 de Chillán a Talca estaba anulado. El asiento 12 estaba libre en ese tramo y ocupado de Concepción a Chillán y de Talca a Santiago. |
| 2 | En `6`, vender al cliente 2 un pasaje de Chillán (ID 2) a Talca (ID 4), asiento 12. | Se guardó el pasaje 9 por $7.000. Al reiniciar, estaba vigente, el asiento estaba ocupado en los tres tramos y el reporte sumaba $39.000. |
| 3 | En `7`, confirmar la anulación del pasaje 9. | Al reiniciar, el pasaje figuraba como anulado. Solo se liberó Chillán–Talca. Los dos tramos vecinos siguieron ocupados y el reporte volvió a $32.000. |
| 4 | Intentar anular otra vez el pasaje 9 y consultar el viaje 2. | El menú avisó que el pasaje ya estaba anulado. El segundo intento conservó los archivos y el viaje 2 siguió recaudando $27.600. |

Al terminar, los cinco archivos de `datos_demo/` seguían idénticos a los del clon original. Los cambios de la demostración quedaron en la copia de `datos/`.
