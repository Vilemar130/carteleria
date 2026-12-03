param(
    [string]$Destino = "C:\Carteleria",
    [switch]$SinAccesos
)
# Instala Carteleria en esta PC. Lo llama INSTALAR.bat. Se puede volver a correr para actualizar:
# el programa se reemplaza, los datos (la base, el logo, lo cargado) se conservan.
$ErrorActionPreference = "Stop"
$Origen = Split-Path -Parent $PSScriptRoot
$Nombre = "Cartel" + "er" + [char]0xED + "a"
$Pythonw = Join-Path $Destino "programa\python\pythonw.exe"
$Arrancar = Join-Path $Destino "programa\arrancar.py"

Write-Host ""
Write-Host "Instalando $Nombre en $Destino" -ForegroundColor Yellow
Write-Host ""

# 1. Si ya estaba andando, se frena para poder reemplazar el programa.
Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith("$Destino\", "OrdinalIgnoreCase") } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1

# 2. El programa: se reemplaza entero.
Write-Host "1/5  Copiando el programa (puede tardar un minuto)..."
robocopy "$Origen\programa" "$Destino\programa" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "No se pudo copiar el programa (robocopy devolvio $LASTEXITCODE)." }

# 3. Los datos: solo la primera vez. Si ya hay una base, no se toca.
if (Test-Path "$Destino\datos\carteleria.db") {
    Write-Host "2/5  Ya habia datos: se conservan como estaban."
} elseif (Test-Path "$Origen\datos") {
    Write-Host "2/5  Copiando los datos iniciales (materiales, precios, clientes, logo)..."
    robocopy "$Origen\datos" "$Destino\datos" /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "No se pudieron copiar los datos (robocopy devolvio $LASTEXITCODE)." }
} else {
    Write-Host "2/5  Este instalador no trae datos: se empieza de cero."
}
if (Test-Path "$Origen\ejemplos") { robocopy "$Origen\ejemplos" "$Destino\ejemplos" /E /NFL /NDL /NJH /NJS /NP | Out-Null }
# El LEEME y la guia del usuario, al lado del programa.
Copy-Item "$Origen\*.txt", "$Origen\*.html" $Destino -Force
# Si la carpeta vino de internet, Windows marca los archivos y pregunta antes de abrirlos.
Get-ChildItem $Destino -Recurse -File | Unblock-File -ErrorAction SilentlyContinue

# 4. Los accesos: uno en el escritorio (abre la pantalla) y uno en Inicio (arranca al prender la PC).
if (-not $SinAccesos) {
    Write-Host "3/5  Creando el acceso en el escritorio y el arranque al prender la PC..."
    $shell = New-Object -ComObject WScript.Shell
    $escritorio = [Environment]::GetFolderPath("Desktop")
    $inicio = [Environment]::GetFolderPath("Startup")

    $acceso = $shell.CreateShortcut((Join-Path $escritorio "$Nombre.lnk"))
    $acceso.TargetPath = $Pythonw
    $acceso.Arguments = "`"$Arrancar`" --abrir"
    $acceso.WorkingDirectory = Join-Path $Destino "programa"
    $acceso.IconLocation = Join-Path $Destino "programa\carteleria.ico"
    $acceso.Description = "Abre $Nombre en el navegador"
    $acceso.Save()

    $arranque = $shell.CreateShortcut((Join-Path $inicio "$Nombre (servidor).lnk"))
    $arranque.TargetPath = $Pythonw
    $arranque.Arguments = "`"$Arrancar`""
    $arranque.WorkingDirectory = Join-Path $Destino "programa"
    $arranque.Description = "Deja $Nombre andando al prender la PC"
    $arranque.Save()
} else {
    Write-Host "3/5  Sin accesos (prueba)."
}

# 5. El permiso para entrar desde otras compus o celulares del local. Pide permiso de administrador;
#    si se rechaza, anda igual en esta PC.
Write-Host "4/5  Permiso para entrar desde otras compus (Windows va a pedir confirmacion)..."
if (-not $SinAccesos) {
    try {
        $orden = "netsh advfirewall firewall delete rule name=Carteleria >nul 2>&1 & netsh advfirewall firewall add rule name=Carteleria dir=in action=allow protocol=TCP localport=8000"
        Start-Process cmd.exe -ArgumentList "/c $orden" -Verb RunAs -Wait -WindowStyle Hidden
        Write-Host "     Listo."
    } catch {
        Write-Host "     No se dio el permiso: anda en esta PC; para las otras, volver a instalar y aceptar." -ForegroundColor DarkYellow
    }
}

# 6. Arrancarlo y abrir la pantalla.
Write-Host "5/5  Arrancando..."
if (-not $SinAccesos) {
    Start-Process -FilePath $Pythonw -ArgumentList "`"$Arrancar`" --abrir" -WorkingDirectory (Join-Path $Destino "programa")
}

$ips = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.InterfaceAlias -notlike "vEthernet*" } |
    ForEach-Object { $_.IPAddress })

Write-Host ""
Write-Host "Listo. $Nombre queda instalado en $Destino" -ForegroundColor Green
Write-Host ""
Write-Host "  En esta PC:      el acceso '$Nombre' del escritorio (o http://localhost:8000)"
foreach ($ip in $ips) {
    Write-Host "  Otras compus o celulares del mismo wifi:  http://$($ip):8000"
}
Write-Host "  Arranca solo al prender la PC. Las otras compus entran mientras esta PC este prendida."
Write-Host ""
