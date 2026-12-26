# Reinicia el servidor del panel (por ejemplo tras cambiar ajustes.json).
Stop-ScheduledTask -TaskName "PanelMovil" -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1
Start-ScheduledTask -TaskName "PanelMovil"
Write-Host "Panel reiniciado."
