# Cambios

## One OS Native 1.0 Beta 8, en desarrollo

- One Icons reúne iconos SVG para aplicaciones, carpetas, formatos, estados y dispositivos. Ajustes ofrece cinco variantes.
- Silver Glass añade los perfiles Essential, Silver Glass y Ultra Glass y una paleta plateada.
- One Store usa una interfaz Qt y los servicios PackageKit y Flatpak. KDE Discover está disponible desde la propia tienda.
- GitHub Actions prepara el paquete firmado 8.0 y prueba la migración partiendo de la imagen verificada de Beta 7.
- Ajustes distingue los canales Beta y Estable. La futura versión estable exige la firma de su etiqueta de lanzamiento.
- El escritorio añade historial de portapapeles en memoria con activación voluntaria, colocación de ventanas por tercios y un editor UTF‑8 con guardado atómico.
- Archivos incorpora renombrado múltiple sin sobreescribir destinos. El buscador local puede recorrer subcarpetas sin bloquear la interfaz.
- El restablecimiento admite copias de una carpeta e inventario de software. La prueba de migración prepara copias de dos cuentas para restaurarlas tras una reinstalación.
- El Centro de control expone entrada de micrófono. Ajustes añade inicio automático de aplicaciones, acceso a clientes de juegos, salud de batería y controladores PCI cuando están disponibles.

## One OS Native 1.0 Build 07

- Se integra el actualizador del canal beta de One OS con verificación de firma, historial y opciones de recuperación.
- Restablecimiento prepara una copia verificada antes de reinstalar y recupera archivos en una carpeta nueva.
- Archivos incorpora pestañas, favoritos, transferencias, búsqueda en subcarpetas y acceso a unidades externas.
- Se incorporan aplicaciones predeterminadas, perfiles Wi-Fi guardados, volumen por aplicación y exportación de diagnóstico.
- El escritorio incorpora acciones del dock, perfiles de monitor, ajuste de texto y controles de inactividad.

## One OS Native 1.0 Build 06

- One Shell y las aplicaciones nativas usan marcos Openbox con cierre, maximizado y minimizado a la derecha, en tema claro y oscuro.
- Picom usa repintado completo en XRender para reducir los restos gráficos en el dock, los paneles y al solapar ventanas.
- El dock abre KDE Discover y su backend Flatpak. Se renuevan los 56 iconos del sistema.
- Ajustes y el Centro de control comparten los estados de radio. Bluetooth permite conectar y desconectar dispositivos emparejados.
- Se añade un bloqueo con imagen de fondo y autenticación de XSecureLock, un arranque animado Plymouth y una identidad visual propia para el instalador.

## One OS Native 1.0 Build 05

- Silver Glass 2.0 incorpora un escritorio despejado, una barra superior con la ventana activa, un dock flotante y 56 iconos originales.
- Ajustes incorpora 27 secciones con carga bajo demanda, búsqueda bilingüe, dispositivos de audio, perfiles de energía, Bluetooth, privacidad, seguridad y copias manuales.
- One Store aporta un catálogo nativo para APT y Flatpak, gestión de fuentes, biblioteca e historial. El Dock ofrece acceso directo a la tienda y One Notes.
- Se incorporan One Notes, Calendar, Calculator, Monitor, Tasks, Clock y Help.
- El escritorio adapta el tamaño de decodificación del fondo al monitor. El modo ligero, la visibilidad de widgets y las animaciones del Dock se pueden configurar.
- La revisión 2 selecciona One Shell en el primer inicio de sesión. Se comprobó el acceso con la cuenta creada por Calamares después de retirar la ISO de QEMU.
- GitHub Actions verifica la ISO y su SHA-256 y genera capturas del escritorio. La publicación pública divide la imagen en tres partes para ajustarse al límite de GitHub.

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
