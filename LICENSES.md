# Licencias y procedencia

## Licencia del código propio

Los nuevos aportes propios de ONE OS identificados con `SPDX-License-Identifier: LicenseRef-One-OS-Proprietary` se rigen por el [aviso de licencia propietaria](LICENSES/LicenseRef-One-OS-Proprietary.txt). El código y los recursos que ya se publicaron bajo MIT conservan los permisos y las condiciones del [texto MIT](LICENSE).

La visibilidad del repositorio se configura en GitHub. Los permisos concedidos por los términos de la plataforma siguen aplicándose al contenido alojado allí.

La base se obtiene de Debian Live KDE oficial, https://www.debian.org/CD/live/ . Los componentes conservan sus licencias originales en /usr/share/doc y sus correspondientes avisos. Debian y KDE mantienen su identidad y atribuciones; One OS es una personalización no oficial.

Antes de distribuir una ISO públicamente, revisa las condiciones de cada paquete incluido, firmware no libre y cualquier marca. Facilita el código fuente correspondiente de los componentes cubiertos por licencias copyleft y los cambios realizados, según sus licencias; el ZIP del constructor no equivale al código fuente completo de todos los paquetes de Debian. No declares una ISO oficial de Debian ni una certificación inexistente.

Los scripts y assets originales de esta entrega pueden usarse, modificarse y distribuirse bajo MIT, cuyo texto se incluye en LICENSE. No se incluyen recursos visuales de Apple.

## Beta 8

Las formas de One Icons y la herramienta que genera los temas SVG son recursos originales de One OS con licencia MIT. Los temas pueden heredar recursos de Breeze y hicolor, y las aplicaciones externas conservan sus propios iconos. One Store consulta los catálogos configurados y entrega las transacciones a PackageKit y Flatpak.

## Build 05

Los binarios añadidos se descargan de los repositorios Debian 13 firmados. Los avisos de cada paquete están en su directorio de documentación dentro de la ISO. Inter se distribuye bajo la licencia SIL Open Font License 1.1. El catálogo de One Store consulta las fuentes configuradas por el usuario. El catálogo no empaqueta ni redistribuye los programas que muestra.

La versión exacta de cada binario se registra en `PACKAGES.tsv`. Los paquetes fuente de Debian y sus versiones se pueden consultar en [Debian Sources](https://sources.debian.org/) y en el [archivo histórico de Debian](https://snapshot.debian.org/). Este comando muestra la correspondencia entre binarios y versiones de sus fuentes en One OS.

```bash
dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\n'
```
