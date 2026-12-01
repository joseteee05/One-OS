# Arquitectura de construcción

1. Descargar el manifiesto SHA-512 firmado de la imagen Debian 13 Live KDE.
2. Verificar la firma con el keyring de roles Debian y una huella de clave CD oficial permitida; seleccionar la imagen amd64 KDE y verificar su hash.
3. Extraer exclusivamente el SquashFS y los metadatos de arranque necesarios; conservar los componentes de arranque originales.
4. Aplicar los cambios definidos en scripts/customize.py y branding/, preservando el ID de distribución, paquetes, instalador y firmware.
5. Recomprimir el sistema de archivos con xz preservando atributos y propietarios; recalcular las sumas del medio modificadas.
6. Reconstruir el medio con xorriso y `-boot_image any replay`. Comprobar la presencia de registros BIOS y UEFI; no es una comprobación de funcionamiento del firmware.
7. Generar SHA-256 e informe de procedencia. No instalar en hardware sin pasar el protocolo de INSTALL.md.

Referencias técnicas:
- https://www.debian.org/CD/live/
- https://www.debian.org/CD/verify
- https://manpages.debian.org/trixie/xorriso/xorriso.1.en.html
- https://develop.kde.org/docs/plasma/scripting/api/
