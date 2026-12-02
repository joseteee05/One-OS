# One OS 1.0 Beta 2 · iOne

Segunda de las ocho compilaciones beta previstas antes de One OS 1.0. One OS arranca en **One Shell**, un escritorio nativo de Qt 6 y Openbox sobre Debian 13. La imagen incluye Calamares y conserva la sesión KDE de Debian como opción de recuperación.

## Probar la beta

En GitHub, abre **Actions → Build One OS ISO** y selecciona la ejecución de la rama `beta-2`. Cuando termine correctamente, descarga el artefacto `OneOS-1.0-beta2-x86_64` y extrae la ISO y `SHA256SUMS.txt`.

En One Shell, abre **Ajustes** desde la barra superior o desde el icono con deslizadores del dock. También puedes buscar «ajustes» o «configuración». En **Personalización → Rendimiento** puedes activar **Modo ligero** para usar paneles opacos y reducir las animaciones.

Consulta [los cambios de esta beta](CHANGELOG.md) y [cómo probar la imagen](INSTALL.md).

## Compilar en Linux x86-64

Usa Debian 13 o Ubuntu 24.04, acceso a Internet, permisos de administrador y espacio para extraer y reconstruir la imagen. Se recomiendan 40–60 GB libres.

```bash
sudo bash scripts/dependencies.sh
bash tests/check.sh
sudo bash build.sh
cd dist
sha256sum --check SHA256SUMS.txt
```

La ISO se genera en `dist/OneOS-1.0-beta2-x86_64.iso`. `ONEOS_WORK` permite usar otro volumen para la compilación, `ONEOS_JOBS` controla los hilos de compresión y `DEBIAN_LIVE_URL` permite elegir un directorio oficial alternativo de imágenes Debian 13. El constructor verifica la firma de Debian y las sumas de la imagen base antes de extraerla.

GitHub Actions prueba las ventanas de One Shell en dos tamaños de pantalla y arranca el escritorio Live en QEMU antes de subir la ISO. El comportamiento en hardware físico y el arranque desde una instalación en disco requieren pruebas propias. [Detalles del escritorio](ONE-SHELL.md) · [Licencias](LICENSES.md)
