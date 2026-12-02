# Cambios

## One OS 1.0 Beta 4 de 8

- Bienvenida se abre al iniciar por primera vez y ofrece acceso directo a la instalación en Live, la red, el teclado y los archivos.
- Ajustes permite buscar redes Wi-Fi, conectarse a redes personales, guardar la distribución de teclado y abrir el gestor de actualizaciones de Debian. Discover admite paquetes Flatpak y permite gestionar sus repositorios.
- Silver Glass usa Picom para componer transparencias, sombras y desenfoque de fondo real. El escritorio admite reducción de movimiento, modo ligero y renderizado alternativo con XRender.
- El dock incorpora posición y ocultación automática. Las notificaciones se agrupan por aplicación, muestran avisos breves y respetan No molestar.
- El menú de sesión admite bloqueo mediante XSecureLock. Calamares se inicia mediante el lanzador de Debian y configura One Shell como sesión prevista.
- La comprobación de la ISO genera un disco virtual vacío y abre el instalador dentro de QEMU.

## One OS 1.0 Beta 3 de 8

- Pantalla detecta los monitores activos en X11 y permite probar su resolución y frecuencia. Restaura el modo anterior si dejas pasar la confirmación.
- El Centro de control reúne Wi‑Fi, Bluetooth, volumen, silencio, tema y modo ligero. Ajustes de red muestra las conexiones activas.
- One Files permite renombrar, copiar, mover y enviar a la papelera. Las operaciones se ejecutan aparte del escritorio y respetan un destino existente.
- El menú de sesión permite reiniciar y apagar con confirmación. La vista de ventanas carga los escritorios y las aplicaciones sin bloquear la interfaz.
- El resumen de GitHub Actions identifica el ZIP de la ISO y muestra dónde descargarlo.

## One OS 1.0 Beta 2 de 8

- Ajustes nativos destacados en la barra superior, el dock y el menú One OS. El buscador reconoce «ajustes» y «configuración», con o sin tilde.
- Ajustes en español según el idioma de la sesión, con páginas de personalización, pantalla, sonido, red, almacenamiento, accesibilidad e información del sistema.
- Modo ligero con paneles opacos y menos animaciones. Las consultas de ventanas, audio y reproducción multimedia ya no esperan en el hilo de la interfaz.
- Controles de ventana, menús y páginas de Ajustes actualizados en Silver Glass.
- One Files mantiene el seguimiento de archivos nuevos al navegar entre carpetas.
- La compilación comprueba que Ajustes se abre desde el dock en X11 y que la aplicación instalada se muestra en el escritorio Live.

## 1.0 Developer Preview — builder inicial
- Constructor basado en remasterización de Debian Live KDE.
- Overlay One OS: fondo, icono, lanzadores, configuración Plasma, nombre del sistema, branding parcial Calamares y GRUB.
- Verificación criptográfica de base, reconstrucción ISO, suma final y flujo manual CI.
- Pruebas estáticas y de fixture; ISO y ejecución en hardware pendientes.
