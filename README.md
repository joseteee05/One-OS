# One OS Native 1.0 Build 05 · iOne

Quinta de las ocho compilaciones beta de One OS 1.0. **One Shell** es un escritorio Qt 6 y Openbox sobre Debian 13. La imagen incluye Calamares y ofrece la sesión KDE de Debian como opción de recuperación.

## Descargar y probar

La publicación de la [Build 05 en GitHub Releases](https://github.com/joseteee05/One-OS/releases/tag/v1.0-b05) ofrece la ISO en tres partes con suma SHA-256. Consulta cómo unirlas en Windows, Linux o macOS en la [guía de descarga](docs/BUILD-05-DOWNLOAD.md).

En [GitHub Actions](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-5) también está el ZIP con la ISO completa. Inicia sesión y abre **Artifacts → OneOS-1.0-B05-x86_64** en la compilación. La [guía de instalación](INSTALL.md) explica cómo probar la imagen en una máquina virtual con un disco descartable.

## Qué cambia

- **Silver Glass 2.0.** Barra superior, dock flotante, 56 iconos propios y fondos claro y oscuro. Los widgets y la barra inferior se pueden activar en Ajustes.
- **Ajustes.** Pantalla de inicio y 27 secciones con buscador. La app reúne Wi-Fi, sonido, pantallas, Bluetooth, energía, privacidad y otras opciones del equipo.
- **One Store.** Catálogo Debian y Flatpak, fichas, biblioteca y actividad. La fuente Flathub se puede habilitar desde la tienda.
- **Aplicaciones locales.** One Notes, Calendar, Calculator, Monitor, Tasks, Clock y Help. One Files, Bienvenida y el Centro de control siguen disponibles desde el escritorio.

Consulta el [informe de la Build 05](docs/BUILD-05.md), la [matriz de funciones](docs/BUILD-05-STATUS.md) y el [historial de cambios](CHANGELOG.md).

## Compilar en Linux x86-64

Usa Debian 13 o Ubuntu 24.04, acceso a Internet, permisos de administrador y espacio para extraer y reconstruir la imagen. Se recomiendan 40–60 GB libres.

```bash
sudo bash scripts/dependencies.sh
bash tests/check.sh
sudo bash build.sh
cd dist
sha256sum --check SHA256SUMS.txt
```

La ISO se genera en `dist/OneOS-1.0-B05-x86_64.iso`. `ONEOS_WORK` permite usar otro volumen y `ONEOS_JOBS` controla los hilos de compresión. El constructor verifica la firma de Debian y la suma de la imagen base antes de extraerla. [Escritorio](ONE-SHELL.md) · [Licencias](LICENSES.md)
