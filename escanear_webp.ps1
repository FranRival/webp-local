# Uso:  .\escanear_webp.ps1 "C:\ruta\carpeta_madre"
param([Parameter(Mandatory=$true)][string]$Carpeta)

$archivos = Get-ChildItem -Path $Carpeta -Recurse -File -Filter *.webp
$bytes    = ($archivos | Measure-Object Length -Sum).Sum
$dirs     = ($archivos | Select-Object -ExpandProperty DirectoryName -Unique).Count

Write-Host "Carpetas con webp : $dirs"
Write-Host "Archivos .webp    : $($archivos.Count)"
Write-Host ("Peso total        : {0:N2} MB ({1:N2} GB)" -f ($bytes/1MB), ($bytes/1GB))
Write-Host ""
Write-Host "Presiona una tecla para correr la SIMULACION (no escribe nada), o Ctrl+C para salir..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

python "$PSScriptRoot\convertir_webp_a_jpg.py" $Carpeta --simular

Write-Host ""
Write-Host "Presiona una tecla para CONVERTIR de verdad, o Ctrl+C para cancelar..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
python "$PSScriptRoot\convertir_webp_a_jpg.py" $Carpeta