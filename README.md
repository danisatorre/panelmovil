# Panel Móvil

Convierte un móvil Android viejo en un panel táctil para tu PC con Windows. Tiene dos pantallas, que se cambian deslizando el dedo:

**Botonera:** abre programas, lanza atajos de teclado y ejecuta comandos en el PC.

![Botonera](capturas/botonera.png)

**PC:** uso y temperatura de la CPU y la gráfica, memoria, ventiladores y FPS del juego (datos de ejemplo).

![Monitor del PC](capturas/pc.png)

El PC ejecuta un pequeño servidor y el móvil muestra el panel en Chrome, conectado por cable USB o por Wi-Fi. En el móvil no se instala ningún APK.

## Qué necesitas

- Un PC con **Windows 10 u 11** y una cuenta de administrador.
- Un móvil **Android** con Chrome. Está probado en Android 10.
- Un **cable USB que transmita datos** (algunos solo cargan).
- Para ver los datos de la gráfica, una **NVIDIA**. Con AMD o Intel todo lo demás funciona, pero la tarjeta GPU y la VRAM salen vacías.

Reserva un rato: hay que instalar tres programas gratuitos en el PC, ejecutar un script y tocar un par de ajustes en el móvil.

---

## Paso 1. Descargar el panel

En la página de este repositorio pulsa **Code → Download ZIP** y descomprímelo en una carpeta fija, por ejemplo `C:\panelmovil`. Dentro tienen que quedar directamente `README.md` y la carpeta `pc`.

No muevas la carpeta después de instalar: Windows arranca el panel desde ahí. Si la mueves, repite el paso 5.

En las instrucciones se usa `C:\panelmovil`. Si eliges otra carpeta, cambia la ruta en los comandos.

## Paso 2. Instalar los programas del PC

### Python (obligatorio)

1. Descárgalo de <https://www.python.org/downloads/> e instálalo. Si el instalador muestra la casilla **"Add python.exe to PATH"**, márcala.
2. Abre PowerShell y ejecuta:
   ```powershell
   py -3 --version
   ```
   Tiene que responder `Python 3.` y un número. Si te propone instalar Python, acepta y repite el comando.

No hace falta instalar ninguna librería.

### adb (necesario para usar el cable USB)

1. Descarga **SDK Platform-Tools for Windows** de <https://developer.android.com/tools/releases/platform-tools>.
2. Descomprímelo dentro de la carpeta `pc`, de forma que quede `C:\panelmovil\pc\platform-tools\adb.exe`.

### LibreHardwareMonitor (temperaturas, ventiladores y consumo)

1. Descarga la última versión de <https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases> y descomprímela en una carpeta fija.
2. Abre `LibreHardwareMonitor.exe` con clic derecho → **Ejecutar como administrador**. Sin ese permiso no lee la temperatura de la CPU.
3. Si te pregunta si quieres instalar **PawnIO**, acepta: es el controlador que usa para leer los sensores.
4. En el menú **Options** marca `Start Minimized`, `Minimize To Tray`, `Minimize On Close` y `Run On Windows Startup`.
5. En **Options → Remote Web Server** deja el puerto `8085`, no actives la autenticación y marca **Run**.
6. Si salta el aviso del firewall de Windows, pulsa **Cancelar**. El panel lo lee desde el propio PC.
7. Comprueba que en el navegador del PC se abre <http://localhost:8085/data.json> y muestra texto.

Si no lo instalas, el panel funciona igual, pero sin temperatura de la CPU, consumo de la CPU ni velocidad de los ventiladores de la placa.

### PresentMon (opcional, para los FPS)

En PowerShell:

```powershell
cd C:\panelmovil\pc
mkdir presentmon -Force
Invoke-WebRequest https://github.com/GameTechDev/PresentMon/releases/download/v2.3.1/PresentMon-2.3.1-x64.exe -OutFile presentmon\PresentMon-2.3.1-x64.exe
```

## Paso 3. Elegir tus botones

El panel viene con 12 botones de ejemplo: Discord, Brave, Steam, Explorador, Claude, VS Code, Terminal, Captura, Micro Discord, Ensordecer, YouTube y Apagar. Los que abran un programa que no tengas darán error al pulsarlos, así que cámbialos por los tuyos en `pc\config\botones.json`. Puedes hacerlo ahora o más adelante; está explicado en [Personalizar los botones](#personalizar-los-botones).

## Paso 4. Atajos de Discord (solo si usas esos botones)

Los botones **Micro Discord** y **Ensordecer** pulsan una combinación de teclas que tienes que crear en Discord:

1. En Discord para Windows abre **Ajustes de usuario → Atajos de teclado** y añade un atajo.
2. Acción de activar o desactivar el **silencio** (*Toggle Mute*): `Ctrl + Alt + Shift + M`.
3. Añade otro para activar o desactivar el **ensordecimiento** (*Toggle Deafen*): `Ctrl + Alt + Shift + D`.

## Paso 5. Instalar el panel en el PC

1. Abre el menú Inicio, escribe `PowerShell`, haz clic derecho y elige **Ejecutar como administrador**. Hazlo desde tu usuario de siempre.
2. Ejecuta:
   ```powershell
   cd C:\panelmovil\pc
   powershell -ExecutionPolicy Bypass -File .\instalar.ps1
   ```
3. Al terminar verás dos direcciones parecidas a estas. **Apúntalas:**
   ```
   Por USB:   http://localhost:8765/?token=AbC123...
   Por Wi-Fi: http://192.168.1.50:8765/?token=AbC123...
   ```
4. Si has instalado PresentMon, **cierra la sesión de Windows y vuelve a entrar**. Hasta entonces no se verán los FPS.

El script abre el puerto 8765 en el firewall (solo en redes privadas y para tu red local), crea una tarea llamada "PanelMovil" que arranca el panel al iniciar sesión y da a tu usuario el permiso para medir FPS.

El **token** es la contraseña del panel. Se genera solo en tu PC y queda guardado en `pc\config\ajustes.json`. No lo compartas.

## Paso 6. Preparar el móvil

Los nombres de los menús cambian un poco según la marca.

1. En **Ajustes → Acerca del teléfono** busca **Número de compilación** y tócalo 7 veces. En Samsung está dentro de **Información de software**. Así aparecen las opciones de desarrollador.
2. Entra en **Ajustes → Opciones de desarrollador** (en algunos móviles está dentro de **Sistema**) y activa **Depuración USB**.
3. Conecta el móvil al PC con el cable.
4. En el móvil saldrá **"¿Permitir depuración USB?"**. Marca **Permitir siempre desde este ordenador** y acepta.

Espera unos 10 segundos. El panel conecta el móvil con el PC y hace que la pantalla no se apague mientras esté enchufado.

Si no sale la pregunta, toca la notificación de USB del móvil y elige **Transferir archivos**. Si sigue sin salir, prueba otro cable o instala el controlador USB de la marca del móvil.

## Paso 7. Abrir el panel en el móvil

1. En el Chrome del móvil abre la dirección **Por USB** completa, con el token. Solo hace falta la primera vez.
2. En el menú **⋮** elige **Instalar aplicación** o **Añadir a pantalla de inicio**.
3. Abre el panel desde el icono nuevo, **Panel**. Se verá a pantalla completa y en horizontal.

Ya está. Desliza el dedo para cambiar entre la botonera y el monitor del PC.

### Usarlo por Wi-Fi

Con el móvil en la misma red que el PC, abre la dirección **Por Wi-Fi**. Funciona igual, pero Chrome no permite instalarlo como aplicación a pantalla completa y se ve la barra del navegador. La red del PC tiene que estar marcada como **Privada** en **Configuración → Red e Internet**.

### Consejos para dejarlo siempre encendido

- Quita la optimización de batería de Chrome para que el móvil no lo cierre.
- Pon el bloqueo de pantalla en **Ninguno** si solo lo usas como panel.
- Un móvil cargando todo el día gasta la batería. Revisa de vez en cuando que no se hinche y, si lo hace, deja de usarlo.

---

## Personalizar los botones

Abre `pc\config\botones.json` con el Bloc de notas, guarda los cambios, cierra del todo el panel en el móvil y ábrelo otra vez. No hay que reiniciar nada en el PC.

Cada botón es un bloque como este:

```json
{ "texto": "Spotify", "icono": "musica", "color": "#1DB954", "accion": "abrir", "valor": "Spotify" }
```

Los bloques van separados por comas, y el último no lleva coma detrás.

| `accion` | Qué pones en `valor` | Ejemplo |
|---|---|---|
| `abrir` | El nombre del programa en el menú Inicio, una ruta o una web | `"Spotify"`, `"C:\\Juegos\\juego.exe"`, `"https://www.youtube.com"` |
| `atajo` | Teclas unidas con `+` | `"ctrl+shift+esc"`, `"play_pausa"` |
| `comando` | Una línea de la consola de Windows (cmd) | `"start powershell"` |
| `script` | La ruta de un `.bat`, `.ps1` o `.py` | `"C:\\scripts\\copia.bat"` |
| `aviso` | Un texto que solo se muestra en el móvil | `"Hola"` |

En las rutas escribe las barras dobles: `C:\\Juegos\\juego.exe`.

Opciones que puedes añadir a un botón:

- `"confirmar": "¿Seguro?"` pide confirmación antes de ejecutarlo.
- `"deshacer": "comando"` muestra durante 28 segundos un botón **Deshacer** que ejecuta ese comando. El botón Apagar usa las dos opciones.

`columnas`, al principio del archivo, indica cuántos botones hay por fila.

**Iconos:** `discord` `navegador` `mando` `carpeta` `claude` `codigo` `terminal` `camara` `micro` `auriculares` `pantalla` `apagar` `musica` `volumen` `play` `web` `estrella` `lapiz` `lupa` `paquete` `avion` `docker` `github` `git` `reiniciar` `parar` `lista`

**Teclas:** letras, números y `ñ`, además de `ctrl` `alt` `shift` `win` `enter` `esc` `tab` `espacio` `backspace` `supr` `insert` `inicio` `fin` `repag` `avpag` `izquierda` `derecha` `arriba` `abajo` `printscreen` `f1` a `f24` `volumen_mas` `volumen_menos` `silenciar` `play_pausa` `siguiente` `anterior` `detener`

## Otros ajustes

Están en `pc\config\ajustes.json`, que se crea al instalar:

| Ajuste | Para qué sirve |
|---|---|
| `puerto` | Puerto del panel. Si lo cambias, repite los pasos 5 y 7. |
| `token` | La contraseña. Si la dejas vacía (`""`), se genera otra al reiniciar. |
| `redes_permitidas` | Redes desde las que se puede entrar. |
| `lhm_url` | Dirección de LibreHardwareMonitor. |
| `adb` | `ruta` permite indicar otra ubicación de `adb.exe`. `pantalla_siempre_encendida` evita que se apague la pantalla. |
| `modo_noche` | Con `"activado": true` oscurece la pantalla entre las horas `desde` y `hasta`. |

Después de cambiarlos, reinicia el panel desde PowerShell como administrador:

```powershell
cd C:\panelmovil\pc
powershell -ExecutionPolicy Bypass -File .\reiniciar.ps1
```

## Si algo falla

El archivo `pc\registro.log` guarda los errores, y al arrancar avisa de los botones cuyo programa no encuentra.

| Problema | Solución |
|---|---|
| El móvil dice "Falta el token" | Abre otra vez la dirección completa, con `?token=...`. |
| La dirección `localhost` no carga en el móvil | Comprueba que existe `pc\platform-tools\adb.exe`, que la depuración USB está activada y que aceptaste el permiso en el móvil. Si acabas de copiar adb, reinicia el panel. |
| Punto rojo arriba a la derecha | El móvil no llega al PC. Revisa el cable y reinicia el panel. |
| El panel no arranca | Ejecuta `schtasks /End /TN PanelMovil` y abre `pc\probar_en_consola.bat` para ver el error. |
| Por Wi-Fi no carga | Comprueba que la red del PC está como Privada y que la IP del PC no ha cambiado. |
| Un botón dice que no encuentra el programa | Pon en `valor` la ruta completa del `.exe`. |
| La botonera sale vacía después de editarla | Hay un error en `botones.json`, casi siempre una coma o unas comillas de más o de menos. |
| No hay temperatura de la CPU ni ventiladores | Abre LibreHardwareMonitor como administrador y comprueba que **Remote Web Server → Run** está marcado. |
| Los FPS dicen "Sin permiso" | Cierra la sesión de Windows y vuelve a entrar. |
| Un atajo no funciona en un programa concreto | Windows no deja enviar teclas a programas abiertos como administrador. |
| La pantalla del móvil se apaga | Activa **Pantalla activa** (o *Permanecer activo*) en las opciones de desarrollador. |

## Seguridad

- El panel solo acepta conexiones de tu red local o del cable USB, y siempre pide el token. Tras 10 intentos fallidos bloquea esa IP durante 5 minutos.
- El móvil solo puede pedir que se pulse un botón de la lista. Los comandos están en el PC.
- La conexión por Wi-Fi no va cifrada: úsala solo en redes de confianza y no abras el puerto en el router.

## Desinstalar

En PowerShell como administrador:

```powershell
cd C:\panelmovil\pc
powershell -ExecutionPolicy Bypass -File .\desinstalar.ps1
```

Después puedes borrar la carpeta. En el móvil, desinstala el icono **Panel** y desactiva la depuración USB.
