# One OS Native 1.0 Build 07

## Actualización

La ISO instala el escritorio como paquete administrado por APT. **Ajustes → Actualizaciones** consulta el canal beta o permite seleccionar un paquete y su firma desde el disco. La firma de Sigstore identifica el flujo oficial de compilación. El actualizador verifica la integridad y la versión, utiliza los bloqueos del gestor de paquetes, conserva una copia de la configuración de arranque y registra el resultado. Reinicia para cargar todos los componentes actualizados.

La Build 07 inicia el canal de actualizaciones. Las instalaciones anteriores requieren su propia migración.

## Restablecimiento y arranque

**Ajustes → Restablecimiento** crea y verifica una copia de los archivos y ajustes del usuario en otra unidad física. Arranca desde un USB de One OS, reinstala y recupera la copia en una carpeta nueva. El instalador presenta el resumen de particiones y requiere confirmación antes de borrar. [Guía de recuperación](../RECOVERY.md)

GRUB oculta el menú cuando detecta una sola instalación sobre un esquema sencillo. Pulsa Esc en UEFI o mantén pulsada Mayús en BIOS para mostrarlo durante el arranque. Los equipos con otras unidades, particiones de sistema o cifrado pueden conservar el menú visible. La sesión **One OS (Recuperación gráfica)** está disponible en el selector de inicio de sesión.

Comprueba Wi‑Fi, Bluetooth, audio, brillo, suspensión, panel táctil y salidas de vídeo en el portátil. [Descarga](BUILD-07-DOWNLOAD.md)
