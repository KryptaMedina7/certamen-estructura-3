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

Por ahora, la opción `1` muestra las seis ciudades en orden, desde Concepción (posición 0) hasta Santiago (posición 5). Con `0` se cierra el programa.

Al abrir el menú por primera vez, el programa crea la carpeta `datos/` con cinco archivos JSON. El de ciudades trae el recorrido. Los de clientes, buses, viajes y pasajes empiezan vacíos.

## Pruebas

```powershell
.\.venv\Scripts\python.exe pruebas.py
```

Las pruebas usan una carpeta temporal. Ahí se puede comprobar, por ejemplo, que al volver a abrir el programa se lean las ciudades guardadas y que un archivo dañado se conserve para revisarlo.
