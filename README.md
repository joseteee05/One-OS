# One OS Native 1.0 Beta 8 · iOne

La octava beta de One OS 1.0 está en validación. **One Shell** usa Qt 6 y Openbox sobre Debian 13. El selector de sesión ofrece recuperación gráfica.

## Descargar y probar

Las compilaciones de Beta 8 se distribuyen en GitHub Actions con su suma SHA-256. La Build 07 verificada sigue disponible para actualizar y comparar. [Compilaciones de Beta 8](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-8) · [Build 07](docs/BUILD-07-DOWNLOAD.md) · [Guía de instalación](INSTALL.md)

## Qué cambia

- **Escritorio.** Silver Glass con tres perfiles y cinco variantes de One Icons. Colocación de ventanas por mitades, tercios y esquinas.
- **Uso diario.** One Text, portapapeles opcional, renombrado múltiple, búsqueda de archivos en segundo plano y One Store sobre PackageKit y Flatpak.
- **Actualización y recuperación.** Paquete firmado para Beta 7, selección de canal y copias verificadas para reinstalar desde USB.
- **Portátiles.** Diagnóstico de hardware, salud de batería cuando el firmware expone los datos y control de micrófono.

[Beta 8](docs/BUILD-08.md) · [Roadmap](ROADMAP.md) · [Auditoría](docs/BUILD-08-AUDIT.md) · [Historial](CHANGELOG.md)

## Compilar en Linux x86-64

Usa Debian 13 o Ubuntu 24.04, acceso a Internet, permisos de administrador y espacio para extraer y reconstruir la imagen. Se recomiendan 40–60 GB libres.

```bash
sudo bash scripts/dependencies.sh
bash tests/check.sh
sudo bash build.sh
cd dist
sha256sum --check SHA256SUMS.txt
```

La ISO se genera en `dist/OneOS-1.0-B08-x86_64.iso`. `ONEOS_WORK` permite usar otro volumen y `ONEOS_JOBS` controla los hilos de compresión. El constructor verifica la firma de Debian y la suma de la imagen base antes de extraerla. [Escritorio](ONE-SHELL.md) · [Licencias](LICENSES.md)
