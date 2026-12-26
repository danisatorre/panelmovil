# Quita la tarea programada y la regla de firewall del Panel Movil (PowerShell como administrador).
Stop-ScheduledTask -TaskName "PanelMovil" -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName "PanelMovil" -Confirm:$false -ErrorAction SilentlyContinue
Get-NetFirewallRule -DisplayName "Panel Movil" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Write-Host "Panel Movil desinstalado. Los archivos siguen en la carpeta."
