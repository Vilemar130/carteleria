param(
    # El Python portatil: el zip "python-3.13.x-embed-amd64.zip" de python.org, o la carpeta
    # programa\python de un instalador ya armado (se copia tal cual, sin bajar nada).
    [Parameter(Mandatory = $true)][string]$PythonPortable,
    # Carpeta con carteleria.db y, si hay, empresa\. Sin esto la app arranca vacia.
    [string]$Datos,
    # Carpeta con DXF de ejemplo.
    [string]$Ejemplos,
    # El icono del acceso del escritorio (.ico).
    [string]$Icono,
    # Donde dejar el resultado. Por defecto, backend\local\instalador (git no lo mira).
    [string]$Salida
)
# Arma Instalador-Carteleria.zip a partir del codigo del repo. Ver LEER-PARA-ARMARLO.md.
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
if (-not $Salida) { $Salida = Join-Path $Repo "backend\local\instalador" }
$Paquete = Join-Path $Salida "Instalador-Carteleria"
$Zip = Join-Path $Salida "Instalador-Carteleria.zip"
$Programa = Join-Path $Paquete "programa"
$PythonDestino = Join-Path $Programa "python"

function Copy-Arbol($desde, $hasta) {
    robocopy $desde $hasta /E /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "No se pudo copiar $desde (robocopy devolvio $LASTEXITCODE)." }
}

if (Test-Path $Paquete) { throw "Ya existe $Paquete. Borrala o usa otra -Salida." }
if (Test-Path $Zip) { throw "Ya existe $Zip. Renombralo (sirve para volver atras) o usa otra -Salida." }
if (-not (Test-Path $PythonPortable)) { throw "No existe $PythonPortable." }
if ($Datos) {
    if (-not (Test-Path (Join-Path $Datos "carteleria.db"))) { throw "En $Datos no hay carteleria.db." }
    $wal = Join-Path $Datos "carteleria.db-wal"
    if ((Test-Path $wal) -and (Get-Item $wal).Length -gt 0) {
        throw "La base tiene cambios sin volcar (carteleria.db-wal): cerra la app o saca una copia con backend\scripts\copiar_base.py."
    }
}

Write-Host "1/5  Compilando la pantalla..."
Push-Location (Join-Path $Repo "frontend")
try {
    if (-not (Test-Path "node_modules")) { npm ci; if ($LASTEXITCODE -ne 0) { throw "Fallo npm ci." } }
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Fallo la compilacion de la pantalla." }
} finally { Pop-Location }

Write-Host "2/5  Copiando el programa..."
New-Item -ItemType Directory -Force $Programa | Out-Null
Copy-Arbol (Join-Path $Repo "frontend\dist") (Join-Path $Programa "pantalla")
Copy-Arbol (Join-Path $Repo "backend\app") (Join-Path $Programa "backend\app")
Copy-Arbol (Join-Path $Repo "backend\alembic") (Join-Path $Programa "backend\alembic")
Copy-Item (Join-Path $Repo "backend\alembic.ini") (Join-Path $Programa "backend")
Copy-Item (Join-Path $PSScriptRoot "arrancar.py") $Programa
if ($Icono) { Copy-Item $Icono (Join-Path $Programa "carteleria.ico") }

Write-Host "3/5  Preparando el Python portatil..."
if (Test-Path $PythonPortable -PathType Container) {
    Copy-Arbol $PythonPortable $PythonDestino
} else {
    Expand-Archive -LiteralPath $PythonPortable -DestinationPath $PythonDestino
    $pth = Get-ChildItem $PythonDestino -Filter "python*._pth" | Select-Object -First 1
    if (-not $pth) { throw "$PythonPortable no parece el Python embebido (no trae el archivo ._pth)." }
    $version = $pth.BaseName -replace "[^0-9]", ""
    $delaPc = (python -c "import sys, struct; print(f'{sys.version_info[0]}{sys.version_info[1]}-{struct.calcsize(chr(80))*8}')")
    if ($delaPc -ne "$version-64") { throw "El Python de la PC ($delaPc) tiene que ser de 64 bits y de la misma version que el portatil ($version)." }
    Set-Content $pth.FullName -Encoding Ascii -Value @("python$version.zip", ".", "Lib\site-packages", "..\backend", "import site")
    python -m pip install --target (Join-Path $PythonDestino "Lib\site-packages") -r (Join-Path $Repo "backend\requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "Fallo la instalacion de las dependencias." }
}
$env:PYTHONDONTWRITEBYTECODE = "1"
& (Join-Path $PythonDestino "python.exe") -c "import app.api.app, uvicorn"
if ($LASTEXITCODE -ne 0) { throw "El Python portatil no puede cargar el servidor." }

Write-Host "4/5  Instrucciones, datos y ejemplos..."
New-Item -ItemType Directory -Force (Join-Path $Paquete "instalador") | Out-Null
Copy-Item (Join-Path $PSScriptRoot "instalar.ps1") (Join-Path $Paquete "instalador")
Copy-Item (Join-Path $PSScriptRoot "INSTALAR.bat"), (Join-Path $PSScriptRoot "LEEME - Carteleria.txt") $Paquete
Copy-Item (Join-Path $Repo "docs\guias\GUIA-DEL-USUARIO.html") (Join-Path $Paquete "Guia del usuario - Carteleria.html")
if ($Datos) {
    # Solo la base y los datos de la empresa: nada de registros, respaldos ni dibujos subidos.
    New-Item -ItemType Directory -Force (Join-Path $Paquete "datos") | Out-Null
    Copy-Item (Join-Path $Datos "carteleria.db") (Join-Path $Paquete "datos")
    if (Test-Path (Join-Path $Datos "empresa")) { Copy-Arbol (Join-Path $Datos "empresa") (Join-Path $Paquete "datos\empresa") }
}
if ($Ejemplos) { Copy-Arbol $Ejemplos (Join-Path $Paquete "ejemplos") }

Write-Host "5/5  Comprimiendo..."
Compress-Archive -Path $Paquete -DestinationPath $Zip
Write-Host ""
Write-Host "Listo: $Zip" -ForegroundColor Green
