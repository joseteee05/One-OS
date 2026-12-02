# Matriz de la Build 05

**Implementada parcialmente** indica un subconjunto del requisito. **Pendiente de validación** indica código presente cuyo comportamiento todavía requiere evidencia. Los resultados de GitHub Actions se registran en esta matriz al terminar la ejecución.

| Área del encargo | Estado inicial | Evidencia o alcance |
| --- | --- | --- |
| Silver Glass 2.0 | Implementada parcialmente | Materiales Qt, dos paletas, desenfoque X11, preferencias de efectos. Shaders y transiciones avanzadas pendientes. |
| One Shell, Dock, lanzador y buscador | Implementada parcialmente | Escritorio, Dock, lanzador y buscador probados en X11. Faltan la gestión completa de anclajes y el índice profundo de archivos. |
| One Settings | Implementada parcialmente | 27 páginas con acceso a servicios reales o herramientas instaladas. Validación de periféricos y acciones administrativas pendiente. |
| One Store | Pendiente de validación | Fichas y catálogos reales, transacciones APT y Flatpak, historial. Falta completar las pruebas de ambos gestores en el sistema instalado. |
| Control Center, notificaciones y concentración | Implementada parcialmente | Wi-Fi, Bluetooth, volumen, temas, brillo interno, avisos y opción No molestar. Capacidades físicas pendientes. |
| Widgets y gestión de ventanas | Implementada parcialmente | Calendario, hora, métricas, MPRIS, escritorios virtuales y acoplamiento. Faltan widgets configurables por aplicación. |
| One Files | Implementada y verificada | La prueba X11 conserva navegación, búsqueda, vista previa y operaciones con archivos de ensayo. |
| One Notes, Calculator, Calendar y Monitor | Pendiente de validación | Aplicaciones Qt locales incorporadas. |
| One Browser, Photos, Music, Video y Terminal | Implementada parcialmente | Integraciones con aplicaciones mantenidas disponibles en la base. Faltan las interfaces nativas especificadas. |
| Resto de aplicaciones originales | No implementada | Mail, Tasks, Clock, Contacts, Text, Camera, Screenshot, Documents, Archive, Disk Utility, Fonts, Preview, Passwords y Help. Algunas funciones están disponibles mediante aplicaciones de Debian. |
| Compatibilidad y juegos | No implementada | Sin pruebas de Wine, Proton, controladores de juego, HDR ni juegos concretos. |
| One Connect y portapapeles | No implementada | Sin servicios propios de sincronización ni historial. |
| Personalización | Implementada parcialmente | Modo claro, oscuro, automático, acento, fondo y opciones de Dock y widgets. Sin tienda de temas propia. |
| One Update | Implementada parcialmente | Consulta de PackageKit y gestión de las actualizaciones Debian. Sin actualización transaccional ni canal propio. |
| Seguridad y privacidad | Implementada parcialmente | Lectura de firmware y AppArmor, permisos Flatpak y bloqueo por xsecurelock. Pendiente auditoría integral y pruebas del sistema instalado. |
| Copias de seguridad | Pendiente de validación | Copia manual a archivo tar.gz. Sin programación ni asistente de restauración. |
| Acceso, bloqueo, instalación y bienvenida | Pendiente de validación | SDDM, xsecurelock, Calamares y Bienvenida. Falta completar la prueba de acceso desde disco con esta compilación. |
| Rendimiento y hardware | Pendiente de validación | Comparación de arranque y RAM en Xvfb. Sin mediciones físicas de GPU, autonomía, suspensión o reanudación. |
| One Services y One UI Framework | Implementada parcialmente | Componentes Qt compartidos y servidor de notificaciones. Sin SDK público ni servicios privados de iOne. |
| One Account, Cloud e Intelligence | No implementada | Servicios desactivados hasta que exista infraestructura funcional. |
| ISO, firmware y descarga | Pendiente de validación | Construcción y pruebas de firmware definidas para GitHub Actions. |
