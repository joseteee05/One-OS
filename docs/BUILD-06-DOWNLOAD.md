# One OS Native 1.0 Build 06

La ISO x86-64 se distribuye en tres partes. Descarga los archivos 00, 01 y 02 de esta publicación junto con `SHA256SUMS.txt`.

En el símbolo del sistema de Windows, dentro de la carpeta de descarga, ejecuta el siguiente comando.

```bat
copy /b OneOS-1.0-B06-x86_64.iso.part00+OneOS-1.0-B06-x86_64.iso.part01+OneOS-1.0-B06-x86_64.iso.part02 OneOS-1.0-B06-x86_64.iso
certutil -hashfile OneOS-1.0-B06-x86_64.iso SHA256
```

En Linux o macOS puedes unir y comprobar la ISO así.

```sh
cat OneOS-1.0-B06-x86_64.iso.part0[012] > OneOS-1.0-B06-x86_64.iso
shasum -a 256 -c SHA256SUMS.txt
```

GitHub Actions ofrece la ISO completa en el artefacto `OneOS-1.0-B06-x86_64`. [Compilaciones de Build 06](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-6)
