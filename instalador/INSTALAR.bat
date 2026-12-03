@echo off
rem Instala Carteleria en C:\Carteleria. Doble clic y esperar. Se puede volver a correr para actualizar.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\instalar.ps1" %*
echo.
pause
