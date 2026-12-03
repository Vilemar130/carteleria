# Cómo armar el instalador

Sale un `Instalador-Carteleria.zip` para Windows de 64 bits. En la computadora donde se
instala no hace falta internet ni instalar nada: se descomprime y doble clic en `INSTALAR.bat`.

## Qué hace falta en la computadora donde se arma

- Windows con PowerShell.
- [Node.js](https://nodejs.org) 20 o más nuevo.
- [Python 3.13](https://www.python.org/downloads/windows/) de 64 bits (`python` en la consola).
- El zip **«Windows embeddable package (64-bit)»** de la misma versión 3.13, de python.org
  (`python-3.13.5-embed-amd64.zip`).
- Internet, para bajar las dependencias.

## Armarlo

Desde la raíz del repositorio:

```powershell
powershell -ExecutionPolicy Bypass -File instalador\armar-instalador.ps1 -PythonPortable C:\ruta\python-3.13.5-embed-amd64.zip
```

El zip queda en `backend\local\instalador\`. Para volver a armarlo, antes mové o borrá lo que
quedó ahí (conviene guardar el zip anterior para poder volver atrás).

## Lo que **no** está en el repositorio

El repositorio es público, así que estos van aparte. Se piden a quien mantiene el sistema y
se pasan por un medio privado:

| Opción | Qué es | Sin ella |
|---|---|---|
| `-Datos <carpeta>` | `carteleria.db` (materiales y precios, **sin trabajos**) y `empresa\` (logo y datos) | La app arranca vacía: se sube la planilla desde Materiales |
| `-Icono <archivo.ico>` | El logo para el acceso del escritorio | Queda el ícono genérico |
| `-Ejemplos <carpeta>` | DXF de ejemplo (el LEEME los menciona) | No hay carpeta `ejemplos` |

Para tener **el mismo** instalador que ya está repartido hacen falta las tres. Si ya hay un
instalador armado, se pueden sacar de ahí y no hace falta bajar Python ni dependencias:

```powershell
powershell -ExecutionPolicy Bypass -File instalador\armar-instalador.ps1 -PythonPortable C:\anterior\programa\python -Datos C:\anterior\datos -Icono C:\anterior\programa\carteleria.ico -Ejemplos C:\anterior\ejemplos
```

(`C:\anterior` es la carpeta del instalador anterior descomprimido.)

## Antes de repartirlo

- Probalo en una sola computadora.
- `datos\` solo se copia la primera vez: al actualizar, los datos de cada computadora se conservan.
- Si cambió algo que se ve, actualizá `LEEME - Carteleria.txt` (acá) y la
  [guía del usuario](../docs/guias/GUIA-DEL-USUARIO.html).
- El zip lleva precios: **no subirlo** al repositorio ni a un lugar público.
