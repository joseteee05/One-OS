# One OS Native 1.0 Build 06 · iOne

Sexta de las ocho compilaciones beta de One OS 1.0. **One Shell** es un escritorio Qt 6 y Openbox sobre Debian 13 con una sesión KDE de recuperación.

## Descargar y probar

La [publicación de Build 06](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b06) ofrece la ISO en tres partes con suma SHA-256. La [guía de descarga](docs/BUILD-06-DOWNLOAD.md) explica cómo unirlas en Windows, Linux y macOS. La [guía de instalación](INSTALL.md) explica cómo probar la imagen en una máquina virtual con un disco descartable.

## Qué cambia

- **Escritorio.** 56 iconos propios con más color y relieve. La composición XRender redibuja las zonas que podían conservar elementos de otras ventanas. Los marcos siguen el tema y muestran los controles a la derecha.
- **Wi-Fi y Bluetooth.** Los controles distinguen entre radio apagada, adaptador ausente y servicio sin respuesta. Bluetooth permite conectar y desconectar dispositivos emparejados.
- **Tienda.** El acceso del dock abre KDE Discover, con soporte de Flatpak.
- **Arranque y bloqueo.** Animación Plymouth, nueva pantalla de bloqueo y marca One OS en los menús de arranque y el instalador.

[Build 06](docs/BUILD-06.md) · [Historial de cambios](CHANGELOG.md) · [Build 05, revisión 2](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b05-r2)

## Compilar en Linux x86-64

Usa Debian 13 o Ubuntu 24.04, acceso a Internet, permisos de administrador y espacio para extraer y reconstruir la imagen. Se recomiendan 40–60 GB libres.

```bash
sudo bash scripts/dependencies.sh
bash tests/check.sh
sudo bash build.sh
cd dist
sha256sum --check SHA256SUMS.txt
```

La ISO se genera en `dist/OneOS-1.0-B06-x86_64.iso`. `ONEOS_WORK` permite usar otro volumen y `ONEOS_JOBS` controla los hilos de compresión. El constructor verifica la firma de Debian y la suma de la imagen base antes de extraerla. [Escritorio](ONE-SHELL.md) · [Licencias](LICENSES.md)
