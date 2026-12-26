@echo off
rem Arranca el servidor en una ventana para ver los mensajes y errores.
rem Antes, para el que corre en segundo plano con:
rem   schtasks /End /TN PanelMovil
cd /d "%~dp0"
py -3 servidor.py
pause
