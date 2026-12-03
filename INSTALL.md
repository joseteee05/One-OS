# Pruebas e instalación

No uses una ISO experimental en tu ordenador principal sin verificarla. Haz una copia de seguridad completa y guarda las claves de recuperación de BitLocker si procede. Prueba primero en máquina virtual y después en un ordenador secundario con disco de pruebas.

## Verificar la descarga

Extrae la ISO y `SHA256SUMS.txt` en la misma carpeta. En Linux, abre esa carpeta en una terminal y ejecuta `sha256sum --check SHA256SUMS.txt`. En Windows, abre PowerShell en esa carpeta y ejecuta `Get-FileHash .\OneOS-1.0-B08-x86_64.iso -Algorithm SHA256`. Comprueba que coincida con los 64 caracteres del archivo `SHA256SUMS.txt`.

## Prueba virtual
En Debian/Ubuntu: `sudo apt install qemu-system-x86 qemu-utils ovmf`.

```bash
./scripts/test-vm.sh dist/OneOS-1.0-B08-x86_64.iso uefi
./scripts/test-vm.sh dist/OneOS-1.0-B08-x86_64.iso bios
```

Cada prueba utiliza un disco QCOW2 temporal vacío. Prueba el modo Live, abre las aplicaciones, instala con Calamares y reinicia. Si la máquina vuelve al USB virtual, usa el menú de arranque y elige su disco virtual. El disco de la prueba se elimina al cerrar QEMU. No se conectan discos físicos.

## Hardware físico
1. Verifica SHA-256 y confirma que las pruebas anteriores han funcionado.
2. Usa una memoria USB de 8 GB o más y Rufus, Etcher o Ventoy para grabar la ISO. Grabar el USB borra su contenido. Comprueba cuidadosamente qué unidad seleccionas.
3. Reinicia y selecciona el USB en el menú UEFI del equipo. No desactives Secure Boot automáticamente; si falla, revisa la compatibilidad de la imagen y firmware.
4. En modo Live comprueba pantalla, Wi-Fi, Bluetooth, sonido, teclado, panel táctil, brillo y almacenamiento. Si conectas un monitor externo, confirma que lo detecta.
5. Abre Calamares desde el escritorio/menú. Selecciona un disco de pruebas; revisa el resumen de particiones antes de confirmar. La opción de borrar disco destruye datos. No se ha certificado el arranque dual, cifrado ni recuperación, no los uses en un equipo de producción sin validar.
6. Cuando termine la instalación, apaga, retira el USB y arranca desde el disco instalado. Verifica la persistencia creando un archivo y reiniciando.
7. Con el trabajo guardado, prueba suspensión y reanudación. Guarda un informe desde **Ajustes → Dispositivos** si algún componente requiere diagnóstico.

[Protocolo de validación del portátil](docs/BUILD-08-HARDWARE.md) · [Actualización a Beta 8](docs/BUILD-08.md) · [Restablecimiento](RECOVERY.md)

El proyecto no automatiza ninguna escritura en dispositivos físicos.

## Validar el arranque desde disco

Usa un nombre de disco nuevo para crear una imagen QCOW2 de prueba. Tras terminar la instalación, cierra la VM y usa el mismo disco en el segundo comando. El segundo arranque se hace con la unidad de CD retirada.

```bash
./scripts/test-vm.sh dist/OneOS-1.0-B08-x86_64.iso uefi oneos-prueba.qcow2
./scripts/test-vm.sh - uefi oneos-prueba.qcow2
```
