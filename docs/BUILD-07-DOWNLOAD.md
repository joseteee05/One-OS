# One OS Native 1.0 Build 07

La ISO x86-64 se distribuye en tres partes. Descarga los archivos 00, 01 y 02 de esta publicación junto con `SHA256SUMS.txt`.

En el símbolo del sistema de Windows, dentro de la carpeta de descarga, ejecuta el siguiente comando.

```bat
copy /b OneOS-1.0-B07-x86_64.iso.part00+OneOS-1.0-B07-x86_64.iso.part01+OneOS-1.0-B07-x86_64.iso.part02 OneOS-1.0-B07-x86_64.iso
certutil -hashfile OneOS-1.0-B07-x86_64.iso SHA256
```

En Linux o macOS puedes unir y comprobar la ISO así.

```sh
cat OneOS-1.0-B07-x86_64.iso.part0[012] > OneOS-1.0-B07-x86_64.iso
shasum -a 256 -c SHA256SUMS.txt
```

GitHub Actions ofrece la ISO completa en el artefacto `OneOS-1.0-B07-x86_64`. [Compilaciones de Build 07](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-7)

Para la primera instalación en un portátil, arranca en modo Live y comprueba la pantalla, el sonido, el Wi-Fi, el Bluetooth y el almacenamiento. Conserva una copia de seguridad externa y revisa el resumen de discos y particiones.

El paquete oneos-desktop y su archivo .sigstore.json pertenecen al canal de actualizaciones de One OS. La pantalla **Ajustes → Actualizaciones** los obtiene y verifica.

[Guía de instalación en un portátil](https://github.com/joseteee05/One-OS/blob/beta-7/INSTALL.md)
