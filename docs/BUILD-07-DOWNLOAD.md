# One OS Native 1.0 Build 07

Inicia sesión en GitHub y descarga el ZIP de Build 07. Extrae `OneOS-1.0-B07-x86_64.iso` y `SHA256SUMS.txt` en la misma carpeta. El ZIP ocupa aproximadamente 4,26 GB. [Descargar desde GitHub Actions](https://github.com/joseteee05/One-OS/actions/runs/47126737943/artifacts/15734868672)

En Windows, abre el símbolo del sistema en la carpeta donde extrajiste los archivos. Compara la suma que devuelve el comando con la de `SHA256SUMS.txt`.

```bat
certutil -hashfile OneOS-1.0-B07-x86_64.iso SHA256
```

En Linux o macOS puedes comprobar la ISO con este comando.

```sh
shasum -a 256 -c SHA256SUMS.txt
```

Para la primera instalación en un portátil, arranca en modo Live y comprueba la pantalla, el sonido, el Wi-Fi, el Bluetooth y el almacenamiento. Conserva una copia de seguridad externa y revisa el resumen de discos y particiones.

Para aplicar la actualización firmada, extrae `oneos-desktop_beta7.1_all.deb` del ZIP anterior y coloca su archivo `.sigstore.json` en la misma carpeta. Elige el paquete en **Ajustes → Actualizaciones**. [Descargar la firma](https://github.com/joseteee05/One-OS/actions/runs/47126737943/artifacts/15734908672)

[Guía de instalación en un portátil](https://github.com/joseteee05/One-OS/blob/beta-7/INSTALL.md)
