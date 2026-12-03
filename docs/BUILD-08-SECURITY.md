# Verificaciones de seguridad de One OS Beta 8

| Área | Comprobación o control |
|---|---|
| Base de la ISO | El constructor verifica la firma Debian del manifiesto SHA-512 con las claves de la imagen oficial y compara la ISO de origen con ese manifiesto. GitHub verifica el SHA-256 de la ISO resultante. [Constructor](../build.sh) |
| Paquete de actualización | Cosign verifica la integridad del `.deb`, su certificado, la identidad del flujo oficial de Beta 8 y el emisor OIDC. Una prueba sobre Beta 7 rechazó el paquete alterado y aceptó el original. [Migración de ensayo](https://github.com/joseteee05/One-OS/actions/runs/47166229533/job/144485748813) |
| Instalación y privilegios | Polkit autoriza el ejecutable de mantenimiento a un administrador de la sesión activa. El actualizador copia archivos regulares con un límite de tamaño, rechaza enlaces directos y exige una versión más reciente del paquete esperado. [Política](../branding/org.oneos.maintain.policy) · [Actualizador](../branding/one_updates.py) |
| Identidad estable | La versión `1.0` exige la firma de la etiqueta `v1.0`. Se probaron el orden de versiones, los límites del canal y los firmantes previstos con datos de ensayo. [Pruebas](../tests/maintenance.py) |
| Copias externas | Se comprueban tamaño y SHA-256 de los archivos de respaldo y del inventario de aplicaciones. La restauración verifica la copia, valida las entradas del archivo y las extrae a una carpeta nueva. [Recuperación](../branding/one_recovery.py) |
| Sesión y portapapeles | QEMU confirmó autenticación de la sesión instalada y bloqueo. One Clipboard es voluntario, conserva el historial en memoria y omite selecciones de archivos y formatos confidenciales reconocidos. [Validación](BUILD-08-VALIDATION.md) · [Portapapeles](../branding/one_clipboard.py) |

La copia externa contiene los archivos personales sin cifrar. La validación pendiente incluye Secure Boot y cifrado en equipos reales, más casos de interrupción de actualización y una revisión completa de los servicios privilegiados, permisos de aplicaciones y dependencias. El `PACKAGES.tsv` y `APT-SOURCES.txt` permiten identificar lo que se incluyó en la ISO. [Artefacto de compilación](https://github.com/joseteee05/One-OS/actions/runs/47170861679/artifacts/15759539161)
