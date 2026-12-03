# Validación de One OS Beta 8

## Evidencia registrada

| Prueba | Resultado | Fuente |
|---|---|---|
| ISO de prueba `e699ee7` | Construcción, SHA-256, modo Live en BIOS/UEFI, instalación UEFI, inicio desde disco y bloqueo de sesión comprobados en QEMU | [Compilación](https://github.com/joseteee05/One-OS/actions/runs/47166229533/job/144466951080) |
| Actualización 07 a 08 `e699ee7` | La ISO original de Beta 7 instaló `1.0~beta8.0`. La prueba rechazó la alteración de la descarga, verificó la firma, comprobó dos cuentas, verificó una copia externa y leyó el documento después de reiniciar | [Migración](https://github.com/joseteee05/One-OS/actions/runs/47166229533/job/144485748813) |
| Firma del paquete de Beta 8 | Cosign verificó el certificado del workflow oficial sobre `refs/heads/beta-8` y su emisor OIDC | [Paquete firmado](https://github.com/joseteee05/One-OS/actions/runs/47166229533/artifacts/15756558032) |
| Escritorio | Pruebas en X11 virtual a HD, Full HD, QHD y 4K. Controles de ventana, tienda, Ajustes, Archivos, bloqueo, etiquetas de iconos y perfiles disponibles según la sesión | [Capturas de CI](https://github.com/joseteee05/One-OS/actions/runs/47166229533/artifacts/15757241151) |
| Código y aislamiento | Pruebas locales de portapapeles voluntario y exclusión de marcas secretas, texto UTF-8 con saltos CRLF, conflictos al renombrar, integridad de copias e inventario, versión estable y separación de firmantes | [Pruebas](../tests) |

La candidata `45602bc` se compila y verifica por separado. Su migración incluye una reinstalación desde la ISO en un disco virtual distinto, la restauración de copias de dos cuentas y transacciones de One Store con PackageKit y Flatpak. [Ejecución](https://github.com/joseteee05/One-OS/actions/runs/47170861679)

## Pendientes para el cierre

- One Browser original necesita el proyecto o paquete Linux del propietario. La edición de ensayo conserva el navegador de respaldo identificado con su nombre.
- El canal Estable tiene pruebas de selección, versión y firmante. Falta un paquete 1.0 firmado desde su etiqueta real.
- No se ha promovido el paquete a GitHub Releases. La actualización de ensayo carga el archivo firmado desde un medio local, igual que el actualizador de Beta 7.
- Secure Boot, multiboot, aceleración GLX, Wi-Fi físico y suspensión requieren pruebas independientes del portátil.
- La traducción al catalán cubre los controles principales y la pantalla de bloqueo. Queda por completar la traducción de todas las aplicaciones y del asistente.
- Las funciones avanzadas de la tienda, parte del catálogo de aplicaciones originales y los servicios que requieren infraestructura siguen abiertos en la auditoría.

[Roadmap](../ROADMAP.md) · [Auditoría de partida](BUILD-08-AUDIT.md) · [Instalación](../INSTALL.md)
