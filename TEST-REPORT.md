# Estado de pruebas de One OS Developer Preview

| Comprobación | Estado |
|---|---|
| Sintaxis Bash y Python | Verificada con tests/check.sh |
| Validez XML de assets SVG | Verificada con tests/check.sh |
| Personalización de rootfs y manifest | Prueba de fixture, no Debian real |
| Descarga oficial y firma OpenPGP | Implementada, pendiente de ejecutar con Internet |
| SquashFS / xorriso | Implementados, pendientes de ejecutar |
| ISO final | No generada en el entorno actual |
| Arranque UEFI / BIOS | No probado |
| Secure Boot | No probado |
| KDE y personalización gráfica | No probado en ejecución |
| Calamares / instalación / persistencia | No probado |
| Hardware físico | No probado |

Bloqueos constatados: DNS de deb.debian.org no disponible; no hay live-build, xorriso, mksquashfs, debootstrap ni QEMU instalados; el proceso carece de CAP_SYS_ADMIN. No se han inventado resultados. El workflow genera un informe de estructura de arranque y checksum si la compilación termina, pero eso no sustituye a pruebas reales.
