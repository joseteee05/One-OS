# Validación de One OS Beta 8

## Evidencia registrada

| Prueba | Resultado | Fuente |
|---|---|---|
| ISO de prueba `e699ee7` | Construcción, SHA-256, modo Live en BIOS/UEFI, instalación UEFI, inicio desde disco y bloqueo de sesión comprobados en QEMU | [Compilación](https://github.com/joseteee05/One-OS/actions/runs/47166229533/job/144466951080) |
| Actualización 07 a 08 `e699ee7` | La ISO original de Beta 7 instaló `1.0~beta8.0`. La prueba rechazó la alteración de la descarga, verificó la firma, comprobó dos cuentas, verificó una copia externa y leyó el documento después de reiniciar | [Migración](https://github.com/joseteee05/One-OS/actions/runs/47166229533/job/144485748813) |
| Firma del paquete de Beta 8 | Cosign verificó el certificado del workflow oficial sobre `refs/heads/beta-8` y su emisor OIDC | [Paquete firmado](https://github.com/joseteee05/One-OS/actions/runs/47166229533/artifacts/15756558032) |
| Escritorio | Pruebas en X11 virtual a HD, Full HD, QHD y 4K. Controles de ventana, tienda, Ajustes, Archivos, bloqueo, etiquetas de iconos y perfiles disponibles según la sesión | [Capturas de CI](https://github.com/joseteee05/One-OS/actions/runs/47166229533/artifacts/15757241151) |
| Código y aislamiento | Pruebas locales de portapapeles voluntario y exclusión de marcas secretas, texto UTF-8 con saltos CRLF, conflictos al renombrar, integridad de copias e inventario, versión estable y separación de firmantes | [Pruebas](../tests) |
| Actualización, tienda APT y recuperación `abd615d` | Beta 7.0 se actualizó a Beta 8.0 con firma, conservó dos cuentas, verificó ambas copias externas y abrió el documento tras reiniciar. One Store instaló y eliminó Zim con PackageKit. Se reinstaló Beta 8 en otro disco virtual y se restauraron las dos copias desde el disco de respaldo montado en solo lectura | [Prueba en QEMU](https://github.com/joseteee05/One-OS/actions/runs/47169056952/job/144501233131) · [Registros y capturas](https://github.com/joseteee05/One-OS/actions/runs/47169056952/artifacts/15763022915) |
| ISO de prueba `45602bc` | SHA-256, modo Live en BIOS/UEFI, instalación UEFI, inicio desde disco y bloqueo de sesión comprobados en QEMU | [Compilación](https://github.com/joseteee05/One-OS/actions/runs/47170861679/job/144483509076) · [ISO y SHA-256](https://github.com/joseteee05/One-OS/actions/runs/47170861679/artifacts/15759539161) |
| Paquete firmado `45602bc` | Certificado del flujo oficial de Beta 8 y emisor OIDC verificados por Cosign | [Paquete y firma](https://github.com/joseteee05/One-OS/actions/runs/47170861679/artifacts/15759539186) |
| One Store con Flathub | La prueba local usó Flatpak de Debian 13 y un bus D-Bus aislado. Encontró e instaló GNOME Calculator, comprobó que estaba al día y lo desinstaló | [Prueba de transacción](../tests/store-transaction.py) |

La prueba original de migración de `45602bc` agotó su plazo de espera antes de ejecutar el paso de actualización. La captura mostró que la automatización de QEMU perdió la primera letra del comando después de montar el CD de pruebas. Se corrigió el envío del comando y el aislamiento del catálogo Flatpak. La comprobación se relanzó con la misma ISO y el mismo paquete firmado. [Evidencia del fallo de automatización](https://github.com/joseteee05/One-OS/actions/runs/47170861679/artifacts/15764691701) · [Nueva comprobación](https://github.com/joseteee05/One-OS/actions/runs/47183385794)

Otra ejecución de `45602bc` rechazó el paquete alterado, aplicó la actualización auténtica, verificó las dos copias externas e instaló y desinstaló Zim con PackageKit. La prueba posterior de Flatpak se quedó sin espacio al instalar el entorno de GNOME en su carpeta temporal. La prueba se relanzó con sus archivos temporales y el catálogo en el disco instalado de 40 GB. [Registro de migración y espacio](https://github.com/joseteee05/One-OS/actions/runs/47179837844/artifacts/15763778614) · [Verificación sobre disco](https://github.com/joseteee05/One-OS/actions/runs/47187097495)

## Pendientes para el cierre

- One Browser original necesita el proyecto o paquete Linux del propietario. La edición de ensayo conserva el navegador de respaldo identificado con su nombre.
- El canal Estable tiene pruebas de selección, versión y firmante. Falta un paquete 1.0 firmado desde su etiqueta real.
- No se ha promovido el paquete a GitHub Releases. La actualización de ensayo carga el archivo firmado desde un medio local, igual que el actualizador de Beta 7.
- Secure Boot, multiboot, aceleración GLX, Wi-Fi físico y suspensión requieren pruebas independientes del portátil. [Protocolo de pruebas](BUILD-08-HARDWARE.md)
- La traducción al catalán cubre los controles principales y la pantalla de bloqueo. Queda por completar la traducción de todas las aplicaciones y del asistente.
- Las funciones avanzadas de la tienda, parte del catálogo de aplicaciones originales y los servicios que requieren infraestructura siguen abiertos en la auditoría.

[Roadmap](../ROADMAP.md) · [Matriz de requisitos](BUILD-08-REQUIREMENTS.md) · [Verificaciones de seguridad](BUILD-08-SECURITY.md) · [Auditoría de partida](BUILD-08-AUDIT.md) · [Instalación](../INSTALL.md)
