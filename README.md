# One OS Native 1.0 Build 07 · iOne

Séptima de las ocho compilaciones beta de One OS 1.0. **One Shell** es un escritorio Qt 6 y Openbox sobre Debian 13 con una sesión KDE de recuperación.

## Descargar y probar

La [publicación de Build 07](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b07) ofrece la ISO en tres partes con suma SHA-256. La [guía de descarga](docs/BUILD-07-DOWNLOAD.md) explica cómo unirlas en Windows, Linux y macOS. La [guía de instalación](INSTALL.md) explica cómo probar la imagen en una máquina virtual con un disco descartable.

## Qué cambia

- **Actualización y recuperación.** Paquete firmado para actualizar el escritorio y copia verificada para reinstalar desde USB.
- **Archivos.** Pestañas, favoritos, búsqueda en subcarpetas, unidad externa y cola de transferencias.
- **Ajustes.** Perfiles Wi-Fi, copias portátiles de preferencias, volumen por aplicación y aplicaciones predeterminadas.
- **Portátiles.** Preferencias de inactividad, bloqueo al suspender, diagnóstico y menú de arranque adaptable.

[Build 07](docs/BUILD-07.md) · [Historial de cambios](CHANGELOG.md) · [Build 05, revisión 2](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b05-r2)

## Compilar en Linux x86-64

Usa Debian 13 o Ubuntu 24.04, acceso a Internet, permisos de administrador y espacio para extraer y reconstruir la imagen. Se recomiendan 40–60 GB libres.

```bash
sudo bash scripts/dependencies.sh
bash tests/check.sh
sudo bash build.sh
cd dist
sha256sum --check SHA256SUMS.txt
```

La ISO se genera en `dist/OneOS-1.0-B07-x86_64.iso`. `ONEOS_WORK` permite usar otro volumen y `ONEOS_JOBS` controla los hilos de compresión. El constructor verifica la firma de Debian y la suma de la imagen base antes de extraerla. [Escritorio](ONE-SHELL.md) · [Licencias](LICENSES.md)
