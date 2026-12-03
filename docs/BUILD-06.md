# One OS Native 1.0 Build 06

El escritorio usa marcos Openbox con los botones a la derecha. El tema claro u oscuro se aplica a los marcos y a las aplicaciones de One OS abiertas. Picom mantiene la vía GLX en hardware compatible. La vía XRender repinta la escena completa para prevenir las líneas y fragmentos residuales al cambiar o mover ventanas. Las aplicaciones que dibujan su propia barra de título gestionan sus propios botones.

El icono de la tienda en el dock abre KDE Discover. Sus fuentes se gestionan desde Ajustes de Discover, donde se puede habilitar Flathub. La disponibilidad de las aplicaciones depende de las fuentes activas.

Ajustes distingue si hay adaptador Wi-Fi o Bluetooth y si la radio o el servicio están disponibles. El panel Bluetooth permite conectar y desconectar dispositivos emparejados y abre Blueman para emparejar. Los adaptadores físicos, sus controladores y los periféricos requieren pruebas en el equipo donde se usará la ISO.

El arranque usa Plymouth. El bloqueo muestra una imagen propia y usa la autenticación de XSecureLock. Los menús de arranque y la presentación del instalador muestran One OS. La base Debian y el motor de instalación conservan su información de paquetes y licencias.

El flujo de GitHub Actions comprueba la ISO, el arranque en modo Live con BIOS y UEFI, la instalación en un disco virtual vacío, el inicio de sesión desde el disco y el bloqueo y desbloqueo. [Compilaciones](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-6)
