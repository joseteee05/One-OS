# Auditoría de partida de One OS Beta 8

Base auditada en `beta-7`, commit `57deceb`. Los resultados de la Build 07 corresponden a su ISO identificada por SHA-256. Las pruebas de QEMU y las de X11 en un servidor virtual se registran como evidencia virtual.

| Versión | Evidencia previa | Pendiente al comenzar Beta 8 |
|---|---|---|
| Beta 1 | Constructor Debian Live reproducible en CI, verificación de la base y primer overlay de identidad | Integración de escritorio e instalación completa, desarrolladas después |
| Beta 2 | Wordmark, Ajustes accesible desde el dock, búsqueda bilingüe y arranque X11 | Controles y casos de resoluciones adicionales |
| Beta 3 | Confirmación y reversión del modo de pantalla, operaciones de Archivos y Centro de control | Periféricos físicos y transacciones de software |
| Beta 4 | Primera ejecución, Calamares, composición Picom y pruebas Live | Arranque desde instalación y recuperación, desarrollados después |
| Beta 5 | Apps Qt, catálogo APT/Flatpak y pruebas de transacciones en entornos de ensayo | Integración de la tienda sobre el sistema instalado y navegador original |
| Beta 6 | Correcciones de Openbox y Picom, Discover y XSecureLock en el escritorio | Compositor acelerado y pruebas con gráficas reales |
| Beta 7 | Instalación UEFI, actualización firmada 7.0 a 7.1, copia/restauración externa y persistencia después de reiniciar | Actualización entre builds, reinstalación entre copia y restauración y pruebas físicas |

[Historial](../CHANGELOG.md) · [Matriz de Beta 5](BUILD-05-STATUS.md) · [Prueba de actualización y reinicio en QEMU](https://github.com/joseteee05/One-OS/actions/runs/47134514865)

| Área | Estado de partida | Evidencia o trabajo pendiente |
|---|---|---|
| One Shell, Dock y barra | Implementado parcialmente | X11, perfiles de monitor, anclajes y ocultación. Quedan reordenación, vistas previas fiables y pruebas físicas con varios monitores. |
| Lanzador, búsqueda y notificaciones | Implementado parcialmente | Búsqueda de apps y Ajustes, navegación y D-Bus de avisos probados. Quedan indexación general y horarios. |
| Ventanas y apariencia | Implementado parcialmente | Marcos Openbox, acoplamiento por bordes, temas claro y oscuro, XRender de recuperación y desenfoque GLX. Quedan perfiles gráficos, HiDPI y validación de rendimiento. |
| One Icons | Implementado parcialmente | 56 PNG originales. Faltan fuentes y temas freedesktop extensivos, iconos MIME y variantes. |
| One Settings | Implementado parcialmente | Páginas conectadas a servicios Qt, X11, NetworkManager, BlueZ, CUPS y WirePlumber. Varias funciones se delegan a herramientas del sistema. |
| One Files | Implementado y verificado para operaciones básicas | Pestañas, historial, favoritos, búsqueda, transferencias y conflictos probados. Renombrado masivo, etiquetas y capacidades remotas son requisitos adicionales. |
| One Store | Implementado parcialmente | La Build 07 abre KDE Discover. La implementación Qt histórica de Beta 5 dispone de catálogo, biblioteca y transacciones. |
| Apps nativas | Implementado parcialmente | Notes, Calendar, Tasks, Calculator, Clock, Monitor y Help funcionan como apps Qt. Varias apps multimedia y de terminal son integraciones con software externo. |
| One Browser original | Dependiente de fuente externa | Los repositorios accesibles no contienen el proyecto compilable. Firefox ESR es una aplicación independiente de la base Debian. |
| One Update | Implementado y verificado para 7.0 a 7.1 | Firma, rechazo de paquete alterado, transacción APT conservadora y cuenta preservada. Falta 07 a 08 y una prueba firmada del canal estable. |
| One Backup y Recovery | Implementado parcialmente | Copia externa verificada y restauración en carpeta nueva en QEMU. Falta reinstalar entre ambas operaciones, y quedan fuera inventario restaurable y copia programada. |
| Instalador y arranque | Implementado y verificado en QEMU | ISO Live BIOS/UEFI, instalación UEFI, sesión instalada, bloqueo y reinicio. Secure Boot, multiboot, cifrado y equipos reales pendientes. |
| Hardware portátil, GPU y formatos externos | Pendiente de validación física | Wi-Fi, Bluetooth, audio, tapa, suspensión, autonomía, teclado, trackpad y GPU requieren dispositivos reales. |
| Localización y accesibilidad | Implementado parcialmente | Español e inglés, escalado de texto, reducción de efectos y navegación por teclado en superficies principales. Catalán, lector de pantalla y alta densidad pendientes. |
| Gaming, inteligencia y ecosistema iOne | Dependiente de infraestructura o implementación adicional | Steam, Proton, modelos y proveedores requieren compatibilidad o servicios reales. One ID, One Cloud, One Connect y One Continuity requieren sus proyectos o servicios. |
| Entrega | Implementado y verificado para la Build 07 | Artefacto ISO y SHA en Actions. La actualización entre builds debe probar su propio paquete y conservar la ISO en Actions. |

Las capacidades con evidencia dominan el inventario 30/30/20: la Build 07 cubrió la base de sistema, flujos de uso diario y mejoras de presentación, pero sus pruebas disponibles no certifican los 80 puntos como completados.
