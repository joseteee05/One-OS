# Matriz de la Build 05

**Implementada parcialmente** indica un subconjunto del requisito. **Pendiente de validación** indica código presente cuyo comportamiento todavía requiere evidencia. Los resultados de GitHub Actions se registran en esta matriz al terminar la ejecución.

| Área del encargo | Estado inicial | Evidencia o alcance |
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
| Acceso, bloqueo, instalación y bienvenida | Implementada parcialmente | Calamares terminó en un disco virtual vacío y SDDM abrió el inicio de sesión desde ese disco. Se ajustó la selección inicial de One Shell para la revisión siguiente. |
| Rendimiento y hardware | Implementada parcialmente | Cinco muestras por versión de arranque y memoria de One Shell en Xvfb. Sin mediciones físicas de GPU, autonomía, suspensión o reanudación. |
| One Services y One UI Framework | Implementada parcialmente | Componentes Qt compartidos y servidor de notificaciones. Sin SDK público ni servicios privados de iOne. |
| One Account, Cloud e Intelligence | No implementada | Servicios desactivados hasta que exista infraestructura funcional. |
| ISO, firmware y descarga | Implementada y verificada | ISO generada, SHA-256 verificado, arranque BIOS y UEFI y sesión Live con Calamares confirmados. [Pruebas de firmware](https://github.com/joseteee05/One-OS/actions/runs/47005013351). |
