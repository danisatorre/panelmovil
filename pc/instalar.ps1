# Instala el Panel Movil en Windows: regla de firewall y arranque automatico.
# Uso (PowerShell como administrador, dentro de la carpeta pc):
#   powershell -ExecutionPolicy Bypass -File .\instalar.ps1
$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Write-Host "Abre PowerShell como administrador y vuelve a ejecutarlo." -ForegroundColor Red; exit 1 }

# 0. Ajustes propios (el token se genera solo al arrancar el servidor)
if (-not (Test-Path "$dir\config\ajustes.json")) { Copy-Item "$dir\config\ajustes.ejemplo.json" "$dir\config\ajustes.json" }

# 1. Python
$python = $null
try { $python = (& py -3 -c "import sys; print(sys.executable)") 2>$null } catch {}
if (-not $python) { try { $python = (Get-Command python -ErrorAction Stop).Source } catch {} }
if (-not $python -or $python -like "*WindowsApps*") {
  Write-Host "No encuentro Python 3. Instalalo desde https://www.python.org (marca 'Add python.exe to PATH')." -ForegroundColor Red; exit 1
}
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"
Write-Host "Python: $python"

# 2. Firewall: solo red privada y solo la subred local
Get-NetFirewallRule -DisplayName "Panel Movil" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
$puerto = (Get-Content "$dir\config\ajustes.json" -Raw | ConvertFrom-Json).puerto
New-NetFirewallRule -DisplayName "Panel Movil" -Direction Inbound -Protocol TCP -LocalPort $puerto `
  -Profile Private -RemoteAddress LocalSubnet -Action Allow | Out-Null
Write-Host "Firewall: puerto $puerto abierto solo en red Privada y subred local."
# La red real es la que tiene puerta de enlace (asi se ignoran VirtualBox, WSL, etc.)
$red = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -ne $null -and $_.NetAdapter.Status -eq "Up" } | Select-Object -First 1
$perfil = (Get-NetConnectionProfile -InterfaceIndex $red.InterfaceIndex -ErrorAction SilentlyContinue).NetworkCategory
if ($perfil -ne "Private") { Write-Host "OJO: tu red '$($red.InterfaceAlias)' esta como '$perfil'. Cambiala a Privada para usar el panel por Wi-Fi." -ForegroundColor Yellow }

# 3. Arranque automatico al iniciar sesion (necesita tu sesion para los atajos de teclado)
$usuario = "$env:USERDOMAIN\$env:USERNAME"
$accion = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$dir\servidor.py`"" -WorkingDirectory $dir
$disparo = New-ScheduledTaskTrigger -AtLogOn -User $usuario
$ajustes = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
$quien = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName "PanelMovil" -Action $accion -Trigger $disparo -Settings $ajustes -Principal $quien -Force | Out-Null
Write-Host "Tarea programada 'PanelMovil' creada (arranca al iniciar sesion)."

# 4. Permiso para medir FPS con PresentMon: grupo "Usuarios del registro de rendimiento" (SID S-1-5-32-559)
$grupo = Get-LocalGroup -SID "S-1-5-32-559"
$yaEsta = Get-LocalGroupMember -SID "S-1-5-32-559" -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq $usuario }
if (-not $yaEsta) {
  Add-LocalGroupMember -SID "S-1-5-32-559" -Member $usuario -ErrorAction SilentlyContinue
  Write-Host "Usuario anadido al grupo '$($grupo.Name)' (para los FPS). CIERRA SESION y vuelve a entrar para que funcione." -ForegroundColor Yellow
} else {
  Write-Host "Permiso para FPS: ya estaba en el grupo '$($grupo.Name)'."
}
if (-not (Get-ChildItem "$dir\presentmon\PresentMon*.exe" -ErrorAction SilentlyContinue)) {
  Write-Host "Aviso: no hay PresentMon en $dir\presentmon\ (sin el, el panel no muestra FPS)." -ForegroundColor Yellow
}

# 5. Arrancar ahora
Stop-ScheduledTask -TaskName "PanelMovil" -ErrorAction SilentlyContinue
Start-ScheduledTask -TaskName "PanelMovil"
Start-Sleep -Seconds 3
$token = (Get-Content "$dir\config\ajustes.json" -Raw | ConvertFrom-Json).token
$ip = ($red.IPv4Address | Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "=============================================================" -ForegroundColor Green
Write-Host " Por USB:   http://localhost:$puerto/?token=$token"
Write-Host " Por Wi-Fi: http://${ip}:$puerto/?token=$token"
Write-Host " (abre una de estas direcciones UNA vez en el movil; luego ya recuerda el token)"
Write-Host " Registro de errores: $dir\registro.log"
Write-Host "=============================================================" -ForegroundColor Green
