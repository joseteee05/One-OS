# One OS Native 1.0 Build 05

Versión beta para equipos x86-64. La ISO se publica en tres archivos para ajustarse al límite de tamaño de GitHub. Descarga las partes **00**, **01** y **02** de la misma publicación, junto con **SHA256SUMS.txt**.

En Windows, abre **Símbolo del sistema** en la carpeta que contiene las tres partes.

```bat
copy /b OneOS-1.0-B05-x86_64.iso.part00+OneOS-1.0-B05-x86_64.iso.part01+OneOS-1.0-B05-x86_64.iso.part02 OneOS-1.0-B05-x86_64.iso
certutil -hashfile OneOS-1.0-B05-x86_64.iso SHA256
```

En Linux o macOS, reúne las partes desde una terminal.

```sh
cat OneOS-1.0-B05-x86_64.iso.part0[012] > OneOS-1.0-B05-x86_64.iso
shasum -a 256 -c SHA256SUMS.txt
```

Compara el hash con `SHA256SUMS.txt` antes de grabar la ISO. GitHub Actions ofrece la ISO completa de cada ejecución con una cuenta de GitHub. [Ejecuciones de Build 05](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-5)

Cuando arranques desde el medio, selecciona **Live system** para probar el escritorio y abrir el instalador. La publicación incluye un ZIP con 56 capturas reales y el paquete de iconos dibujados para One OS.

Consulta el [informe de la Build 05](https://github.com/joseteee05/One-OS/blob/beta-5/docs/BUILD-05.md) para ver el estado de las funciones y de las pruebas.
