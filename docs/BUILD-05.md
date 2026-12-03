# One OS Native 1.0 Build 05

Build 05 continúa desde el commit `50f0c46` de Beta 4. Se revisaron el prototipo de `main`, la primera sesión de `one-os-native`, las ramas `beta-2`, `beta-3` y `beta-4`, los lanzadores, scripts de construcción, dependencias, instalador y pruebas. La base conservada es Debian 13 KDE Live con repositorios firmados, Python/PyQt, One Shell, Openbox, Picom, SDDM y Calamares.

## Cambios

- Silver Glass 2.0 adopta plata, grafito y acentos violeta. Los paneles de Qt tienen material claro y oscuro. Picom mantiene desenfoque de fondo real en X11, con GLX cuando se detecta un renderizador GPU y XRender en software. Se conserva el modo ligero. El fondo se decodifica al tamaño de pantalla y se evita una segunda textura completa de desenfoque.
- El escritorio predeterminado combina una barra superior compacta con un dock flotante y un fondo original. Ajustes permite activar el modo de barra inferior y los widgets. El código del proyecto genera 56 iconos PNG con `scripts/make-icons.py`.
- Ajustes abre en un resumen del equipo y muestra 27 secciones consultables por nombres y palabras clave en inglés y español. Las páginas cargan al abrirlas. Se añaden paneles de Bluetooth, almacenamiento, energía, audio, privacidad, seguridad y periféricos. Las acciones avanzadas enlazan con herramientas instaladas de Debian y KDE.
- One Store consulta el índice APT y las fuentes Flatpak configuradas. El catálogo Debian se organiza en colecciones editoriales basadas en paquetes reales. La tienda usa PackageKit para APT y Flatpak para instalaciones de usuario. Muestra el progreso que publica el motor, errores e historial local. Habilitar Flathub requiere una acción explícita.
- One Notes edita archivos UTF-8 con guardado atómico. One Calendar guarda eventos locales por fecha. One Calculator comparte el evaluador de operaciones de One Search. One Monitor lee recursos y procesos locales. One Tasks guarda tareas locales, One Clock ofrece zonas horarias, cronómetro y temporizador, y One Help abre la documentación dentro de la sesión.
- Ajustes permite crear una copia manual en un archivo tar.gz nuevo fuera del árbol de origen. SDDM desactiva la aparición automática del teclado virtual para dejar visibles los campos de acceso.

## Dependencias y licencias

El ZIP de la ISO incluye `PACKAGES.tsv`, con paquete, versión y arquitectura de la raíz final. `APT-SOURCES.txt` recoge las fuentes resueltas en la raíz durante la compilación. Los avisos de software distribuido están en `/usr/share/doc/<paquete>/copyright` dentro de la ISO. Véase [LICENSES.md](../LICENSES.md) para atribuciones y la licencia del código propio.

| Función | Dependencias principales añadidas |
| --- | --- |
| Tienda Debian | PackageKit y su backend APT |
| Tienda Flatpak y permisos | Flatpak y el módulo KDE Flatpak |
| Canales de audio | PipeWire, WirePlumber y pactl |
| Batería y brillo | power-profiles-daemon y brightnessctl |
| Bluetooth | BlueZ y Blueman |
| Dispositivos y seguridad | xinput, usbutils, pciutils, mokutil y CUPS |
| Tipografía | Inter, SIL Open Font License 1.1 |
| Copia manual | GNU tar y gzip de Debian |

## Validación

GitHub Actions construye la ISO, comprueba SHA-256, abre la sesión Live, ejecuta pruebas automáticas de escritorio y guarda capturas aparte. La [ejecución de la revisión visual](https://github.com/joseteee05/One-OS/actions/runs/47001039178) completó la ISO, su SHA-256 y la prueba básica del modo Live. La publicación falló inicialmente por permisos de escritura en el directorio de la ISO. La [ejecución de publicación](https://github.com/joseteee05/One-OS/actions/runs/47003668517) publicó el mismo archivo verificado en tres partes. Se comprobó la respuesta HTTP 206 de cada enlace público. [Descarga, sumas, inventario y capturas](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b05). Las capturas de prevalidación corresponden al código de la compilación ejecutándose en X11 virtual. Se seleccionó la entrada Live del menú y se alcanzó el escritorio tanto con SeaBIOS como con OVMF en QEMU. [Arranque BIOS y UEFI](https://github.com/joseteee05/One-OS/actions/runs/47005013351).

La revisión 2 corrigió la selección inicial de la sesión. GitHub generó la ISO corregida y verificó el modo Live. La prueba de disco se repitió sobre ese mismo archivo con las utilidades QEMU completas. Se confirmó la selección predeterminada de One Shell, la instalación con Calamares y el acceso con la cuenta creada después de retirar la ISO. [Validación y publicación de la revisión 2](https://github.com/joseteee05/One-OS/actions/runs/47009594782) · [Descarga de la revisión 2](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b05-r2).

## Rendimiento

Cinco arranques por versión alternados en la misma máquina con sus configuraciones de escritorio predeterminadas, con Xvfb, Openbox y Picom XRender a 1672 × 941. El tiempo se mide desde el inicio del script de sesión hasta el marcador de escritorio listo. La memoria residente corresponde al proceso One Shell tres segundos después.

| Versión | Tiempo mediano | Memoria residente mediana |
| --- | ---: | ---: |
| Beta 4 | 2,16 s | 113,5 MiB |
| Build 05 revisada | 1,96 s | 76,2 MiB |

En esta prueba el marcador se alcanzó un 9 % antes y One Shell usó un 33 % menos memoria residente. Los datos excluyen Linux, Xorg, Picom y las aplicaciones. No se midieron los FPS ni el tiempo de arranque desde un SSD físico. La prueba se puede repetir con `tests/benchmark-shell.sh`.

## Alcance y limitaciones

La edición nativa usa X11. Quedan pendientes la refracción por shaders, Wayland nativo, validación física de pantalla, GPU, audio y radios, y evaluación de fluidez en varios equipos. Las páginas de Ajustes que abren herramientas KDE conservan las limitaciones de esos módulos en Openbox. El respaldo manual no incluye un asistente de restauración ni programación.

La tienda trabaja con fuentes ya configuradas. Faltan capturas y licencias en las fichas cuando los motores no las devuelven, las operaciones en paralelo, las actualizaciones en lote y el portal de publicación. La biblioteca Debian enumera paquetes instalados. One Store sólo tramita la desinstalación de un paquete Debian de aplicación que no exige retirar otros paquetes en la simulación de APT. Para tareas administrativas de paquetes existen las herramientas de Debian.

Se mantienen las integraciones con aplicaciones Debian y KDE, incluido Firefox ESR si está en la imagen. El catálogo solicitado de 26 aplicaciones, One Connect, el historial del portapapeles, juegos con compatibilidad comprobada y el ecosistema de servicios son trabajos posteriores. No se habilitan cuentas de iOne, nube ni IA. La [matriz de validación](BUILD-05-STATUS.md) detalla cada bloque.
