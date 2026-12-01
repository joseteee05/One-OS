# One OS 1.0 Developer Preview — iOne

**Constructor de ISO, no ISO compilada.** Este proyecto es una primera base técnica experimental. Reutiliza la imagen Debian 13 Live KDE oficial (que ya se genera con live-build) y modifica su sistema de archivos. Se ha elegido remasterización en lugar de una construcción desde cero con live-build para preservar la configuración original de Calamares, los controladores, la base de paquetes y los mecanismos de arranque. No contiene un escritorio web ni un ejecutable de Windows.

## Opción 1 — GitHub Actions
1. Descomprime este ZIP y sube **el contenido de OneOS-Builder** a un repositorio de GitHub (incluye la carpeta oculta `.github`). No subas la carpeta `.work` ni `dist`.
2. En Actions, abre `Build One OS ISO`, habilita los workflows si hace falta y pulsa `Run workflow`.
3. Si la ejecución concluye correctamente, en Artifacts aparecerá `OneOS-1.0-x86_64`. Descarga el ZIP generado y extrae `OneOS-1.0-x86_64.iso` y `SHA256SUMS.txt`.
4. El proceso requiere espacio, acceso a Debian y cuota de almacenamiento de artefactos de GitHub suficiente para varios GB. Si el runner falla por espacio o cuota, usa la opción local.

## Opción 2 — Linux físico o VM de compilación x86-64
Recomendado Debian 13 o Ubuntu 24.04, al menos 8 GB de RAM y 40–60 GB de espacio libre. Requiere Internet, sudo y herramientas de SquashFS y xorriso. El sistema resultante no depende de la VM de compilación.

```bash
sudo bash scripts/dependencies.sh
bash tests/check.sh
sudo bash build.sh
cd dist
sha256sum --check SHA256SUMS.txt
```

La ISO se genera en `dist/OneOS-1.0-x86_64.iso` si todos los pasos se completan correctamente. Puedes usar `ONEOS_WORK=/ruta/con/espacio` para ubicar la carpeta de trabajo en otro volumen y `ONEOS_JOBS=4` para cambiar la concurrencia de compresión. El directorio `.work` conserva la ISO original verificada para futuras compilaciones. Para seleccionar una versión histórica, configura `DEBIAN_LIVE_URL` con la ruta HTTPS oficial a su directorio de imágenes, firmas y sumas.

## Qué implementa esta primera base
- Descarga oficial autenticada mediante firma OpenPGP, huella de clave Debian CD y SHA-512.
- Personalización del sistema, nombre y marca One OS, fondo vectorial original, icono, configuración inicial de barra superior y dock de Plasma 6.
- Accesos con marca One Files, One Browser, One Settings y One Store sobre aplicaciones reales ya presentes (Dolphin, Firefox ESR u otro navegador incluido, System Settings, Discover). No son nuevas aplicaciones independientes. Se omiten accesos que no existan en la base.
- Diálogo nativo de información de sistema y personalización parcial del texto del instalador Calamares.
- Reconstrucción de la ISO mediante xorriso con reproducción del equipo de arranque original, actualización de sumas de integridad, inspección de registros El Torito BIOS/UEFI y SHA-256 final.

## Qué no está terminado
No se ha podido generar ni arrancar la ISO en el entorno de creación del proyecto: no tiene conectividad DNS hacia Debian, no dispone de herramientas de imagen ni de permisos de montaje suficientes. Los tests de scripts son estáticos o con datos de prueba, no un test de instalación. El efecto Liquid Glass completo, nuevos programas nativos de iOne, servicios de cuenta, IA, recovery ISO separada, Secure Boot verificado, instalación dual y compatibilidad física no están certificados. Se mantienen ID=debian y los repositorios originales para no romper la gestión de paquetes. Las actualizaciones de KDE pueden sobrescribir algunos archivos de personalización; el siguiente paso de ingeniería es empaquetar el overlay y establecer un tema/look-and-feel propio.

No se promete una compilación bit a bit reproducible: la URL predeterminada sigue las publicaciones Debian 13 y la fecha/compresión pueden variar. Los metadatos de la base se registran en dist.

Consulta INSTALL.md antes de instalar, TEST-REPORT.md para el estado y LICENSES.md antes de redistribuir.
