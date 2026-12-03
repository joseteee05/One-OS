# Matriz de la Build 05

**Implementada parcialmente** indica un subconjunto del requisito. **Pendiente de validación** indica código presente cuyo comportamiento todavía requiere evidencia. Los resultados de GitHub Actions se registran en esta matriz al terminar la ejecución.

| Área del encargo | Estado | Evidencia o alcance |
| --- | --- | --- |
| Silver Glass 2.0 | Implementada parcialmente | Materiales Qt, dos paletas, desenfoque X11, preferencias de efectos. Shaders y transiciones avanzadas pendientes. |
| One Shell, Dock, lanzador y buscador | Implementada parcialmente | Escritorio, Dock, lanzador y buscador probados en X11 en dos tamaños. También se probó la barra inferior opcional. Faltan la gestión completa de anclajes y el índice profundo de archivos. |
| One Settings | Implementada parcialmente | 27 páginas con acceso a servicios reales o herramientas instaladas. Validación de periféricos y acciones administrativas pendiente. |
| One Store | Implementada parcialmente | Instalación y desinstalación de XTerm con PackageKit y de GNOME Calculator desde Flathub en ejecutores desechables. Se comprobaron dpkg e instalación Flatpak de usuario. Quedan pendientes las autorizaciones administrativas en One OS instalado. [APT](https://github.com/joseteee05/One-OS/actions/runs/47001039178) · [Flatpak](https://github.com/joseteee05/One-OS/actions/runs/46998343711). |
| Control Center, notificaciones y concentración | Implementada parcialmente | Wi-Fi, Bluetooth, volumen, temas, brillo interno, avisos y opción No molestar. Capacidades físicas pendientes. |
| Widgets y gestión de ventanas | Implementada parcialmente | Calendario, hora, métricas, MPRIS, escritorios virtuales y acoplamiento. Faltan widgets configurables por aplicación. |
| One Files | Implementada y verificada | La prueba X11 conserva navegación, búsqueda, vista previa y operaciones con archivos de ensayo. |
| One Notes, Calculator, Calendar y Monitor | Implementada y verificada | Pruebas locales en X11 de guardado y reapertura de una nota UTF-8, persistencia y eliminación de un evento, cálculo y lectura de procesos y recursos. |
| One Tasks, Clock y Help | Implementada y verificada | Persistencia de tareas y su estado, horas en varias zonas, cronómetro, fin del temporizador y lectura de la ayuda local en X11. |
| One Browser, Photos, Music, Video y Terminal | Implementada parcialmente | Firefox ESR se abrió desde One Search y cargó debian.org en el modo Live mediante la red NAT de QEMU. Las otras integraciones dependen de la base instalada. [Prueba del navegador](https://github.com/joseteee05/One-OS/actions/runs/47006292898). |
| Resto de aplicaciones originales | No implementada | Mail, Contacts, Text, Camera, Screenshot, Documents, Archive, Disk Utility, Fonts, Preview y Passwords. Algunas funciones están disponibles mediante aplicaciones de Debian. |
| Compatibilidad y juegos | No implementada | Sin pruebas de Wine, Proton, controladores de juego, HDR ni juegos concretos. |
| One Connect y portapapeles | No implementada | Sin servicios propios de sincronización ni historial. |
| Personalización | Implementada parcialmente | Modo claro, oscuro, automático, acento, fondo y opciones de Dock y widgets. Sin tienda de temas propia. |
| One Update | Implementada parcialmente | Consulta de PackageKit y gestión de las actualizaciones Debian. Sin actualización transaccional ni canal propio. |
| Seguridad y privacidad | Implementada parcialmente | Lectura de firmware y AppArmor, permisos Flatpak y bloqueo por xsecurelock. Pendiente auditoría integral y pruebas del sistema instalado. |
| Copias de seguridad | Implementada parcialmente | Se verificó que el tar.gz generado contiene el archivo de prueba con su contenido original. Sin programación ni asistente de restauración. |
| Acceso, bloqueo, instalación y bienvenida | Implementada parcialmente | En la revisión 2, Calamares instaló en un disco virtual vacío. Con la ISO retirada, SDDM seleccionó One Shell y la cuenta de prueba abrió el escritorio. Quedan por validar el bloqueo y la suspensión en hardware físico. [Instalación y acceso](https://github.com/joseteee05/One-OS/actions/runs/47009594782). |
| Rendimiento y hardware | Implementada parcialmente | Cinco muestras por versión de arranque y memoria de One Shell en Xvfb. Sin mediciones físicas de GPU, autonomía, suspensión o reanudación. |
| One Services y One UI Framework | Implementada parcialmente | Componentes Qt compartidos y servidor de notificaciones. Sin SDK público ni servicios privados de iOne. |
| One Account, Cloud e Intelligence | No implementada | Servicios desactivados hasta que exista infraestructura funcional. |
| ISO, firmware y descarga | Implementada y verificada | ISO de revisión 2 generada, SHA-256 verificado y arranque BIOS y UEFI en QEMU. Las pruebas independientes de la revisión inicial también confirmaron ese arranque. [Validación de la revisión 2](https://github.com/joseteee05/One-OS/actions/runs/47009594782). |

## Ajustes

| Sección | Estado de la función | Evidencia y trabajo pendiente |
| --- | --- | --- |
| Inicio | Implementada y verificada | Nombre del equipo, usuario, versión y espacio calculados en ejecución. Accesos a las páginas frecuentes. |
| Usuarios | Implementada parcialmente | Usuario y sesiones locales consultados. Las tareas administrativas se delegan a las herramientas del sistema. |
| Wi-Fi | Implementada parcialmente | Descubrimiento y conexión personal con NetworkManager. Se comprobó el análisis de redes y la entrega de la clave al proceso en una prueba aislada. Pendiente una conexión con equipo físico. |
| Bluetooth | Pendiente de validación | Estado consultado a BlueZ. Emparejamiento mediante Blueman cuando está instalado. |
| Red e Internet | Implementada parcialmente | Interfaces y conexiones activas. La sesión Live navegó por Ethernet virtual con NAT. |
| Pantallas | Implementada parcialmente | XRandR detectó la salida en X11. La prueba comprobó la reversión del modo sin confirmar. Pendientes HDR, VRR y pruebas físicas. |
| Apariencia | Implementada y verificada | Capturas de ambos temas y comprobación de persistencia de preferencias visuales en X11. |
| Escritorio y Dock | Implementada parcialmente | Se cambió el diseño de barra y se comprobó la persistencia. Queda pendiente la gestión de anclajes personalizados. |
| Fondo de pantalla | Implementada parcialmente | Carga de una imagen local, fondos claro y oscuro y vista previa. Pendientes fondos animados y configuración por pantalla. |
| Sonido | Pendiente de validación | Volumen de WirePlumber y selección de entradas y salidas mediante pactl. Faltan comprobaciones de audio físico. |
| Notificaciones | Implementada parcialmente | Avisos recibidos mediante D-Bus y comprobados en X11. Pendientes los permisos por aplicación. |
| Concentración | Implementada parcialmente | Preferencia No molestar para avisos. Quedan pendientes los modos programados. |
| Energía y batería | Pendiente de validación | Lectura de la batería, perfiles energéticos y retroiluminación cuando el sistema expone esos servicios. |
| Almacenamiento | Implementada parcialmente | Espacio personal y volúmenes reales. Pendientes el análisis por categorías y la limpieza guiada. |
| Aplicaciones | Implementada parcialmente | Apertura de One Store y consulta del navegador predeterminado. El editor de aplicaciones predeterminadas se delega a KDE. |
| Privacidad | Implementada parcialmente | Consulta de cambios globales de permisos Flatpak y acceso al panel KDE. |
| Seguridad | Implementada parcialmente | Lectura de datos UEFI, Secure Boot y AppArmor. Pendiente la administración integral de firewall y credenciales. |
| Teclado | Implementada parcialmente | Se comprobó y restauró el cambio de distribución X11. Pendientes la retroiluminación y el teclado en pantalla. |
| Ratón y panel táctil | Pendiente de validación | Lectura XInput y acceso a módulos KDE disponibles. |
| Accesibilidad | Implementada parcialmente | Persistencia de la reducción de movimiento y transparencia. Pendientes lector de pantalla y filtros de color. |
| Idioma y región | Implementada parcialmente | Lectura de la configuración regional y acceso al módulo del sistema. One UI incluye inglés y español. |
| Fecha y hora | Implementada parcialmente | Consulta del reloj y zona del sistema. Acceso al módulo de administración de hora. |
| Impresoras y escáneres | Pendiente de validación | Lectura de colas CUPS y acceso a las herramientas instaladas. Sin dispositivos físicos de prueba. |
| Dispositivos | Implementada parcialmente | Enumeración de USB y PCI mediante las utilidades del sistema. Pendiente la compatibilidad de modelos concretos. |
| Actualizaciones | Implementada parcialmente | Consulta de PackageKit y acceso al gestor de actualización del sistema. Pendiente una actualización integral en disco. |
| Copias de seguridad | Implementada parcialmente | Se creó un archivo tar.gz y se comparó el contenido con el original. Pendientes programación y restauración guiada. |
| Información del sistema | Implementada y verificada | Versión, arquitectura, kernel y datos de CPU observados en la sesión de pruebas. |

## Revisiones verificables

La auditoría, la interfaz, el shell, Ajustes, One Store y las aplicaciones se integraron en commits sobre la rama beta-5. El código de iconos se incluye con los archivos renderizados. La construcción de la imagen y las pruebas de escritorio, firmware, instalación y conectividad tienen registros independientes vinculados en este informe. La verificación física sigue abierta.
