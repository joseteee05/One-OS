# Estado de las versiones 1 a 4

| Área | Cubierto en Beta 4 | Pendiente de validar o completar |
| --- | --- | --- |
| Base y arranque | Debian 13 x86-64, systemd, APT, Flatpak disponible, ISO híbrida y prueba Live en QEMU | Instalación completa sin conexión, arranque desde el disco instalado y prueba de BIOS y UEFI en equipos físicos |
| Instalación e identidad | Inicio de Calamares desde Bienvenida, perfil SDDM Silver Glass, número de compilación y accesos de primer inicio | Registro integral de instalación y reinicio, asistente posterior a la instalación con todas las preferencias, sonidos, cursores y colección completa de iconos |
| Escritorio | Dock configurable, buscador, escritorios virtuales, colocación de ventanas, bloqueo, Wi-Fi, teclado, notificaciones agrupadas y No molestar | Compatibilidad completa con múltiples monitores, gestos, menús globales y acciones avanzadas de notificación |
| Silver Glass | Ventanas Qt nativas, composición Picom, desenfoque de fondo, sombras, temas claros y oscuros y reducción de efectos | Refracción avanzada, transiciones de sesión y mediciones de rendimiento en GPU y hardware reales |

La compilación abre Bienvenida, Ajustes y Calamares desde la ISO en QEMU con un disco virtual vacío. Para verificar la instalación completa, el disco QCOW2 debe arrancar en una segunda VM con la unidad de CD retirada. [Prueba del arranque instalado](INSTALL.md#validar-el-arranque-desde-disco)
