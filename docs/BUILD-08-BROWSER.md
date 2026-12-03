# Integración del navegador original de One OS

La primera candidata de Beta 8 se construyó mientras se esperaba el navegador original. El propietario facilitó después el paquete `one-browser` con versión `2026.0.29` para `amd64`. Se verificó su SHA-256, se instaló en Debian 13 con el escritorio de Beta 8 y se abrió una página local desde el lanzador original. La variante de la ISO incorpora ese mismo paquete y lo selecciona para enlaces HTTP y HTTPS en One Shell.

## Abrir la ISO cifrada en Windows

1. Inicia sesión en GitHub, descarga el artefacto cifrado y extrae el ZIP. Guarda la clave recibida en el chat en esa carpeta. [Descarga de la ISO con One Browser](https://github.com/joseteee05/One-OS/actions/runs/47222580261/artifacts/15784506317)
2. Instala age con `winget install --id FiloSottile.age -e`. Abre PowerShell en la carpeta de la descarga.
3. Ejecuta este comando para obtener la ISO.

   ```powershell
   age -d -i .\OneOS-B08-OneBrowser-clave.txt -o .\OneOS-1.0-B08-OneBrowser-x86_64.iso .\OneOS-1.0-B08-OneBrowser-x86_64.iso.age
   ```

4. Comprueba el SHA-256 de la ISO con `Get-FileHash .\OneOS-1.0-B08-OneBrowser-x86_64.iso -Algorithm SHA256` y compáralo con `SHA256SUMS.txt`. [Guía de instalación](../INSTALL.md)

## Material para mantener el navegador

- El repositorio original o `OneBrowser-source.zip` debe incluir código, recursos, licencia, archivos de bloqueo de dependencias y pasos para compilar en Linux. Conserva el historial del repositorio independiente si está disponible.
- Un `one-browser_<versión>_amd64.deb` del proyecto original permite probar instalación y ejecución en Debian 13 x86-64. Facilita la suma SHA-256 o la firma del paquete, la versión y las dependencias del sistema.
- Los instaladores de macOS y Windows sirven como referencia visual y de comportamiento. Debian 13 necesita una compilación nativa para Linux.

## Pruebas de integración

1. Confirmadas la arquitectura, la versión, las dependencias y la ejecución del paquete en Debian 13. El SHA-256 del archivo recibido está fijado en el constructor. [Suma del paquete](../branding/one-browser.sha256)
2. La ISO descargable completó la instalación UEFI, el arranque desde disco, el bloqueo de sesión y la apertura de una página local desde el lanzador original de One Browser. La comprobación adicional de One Browser en Live usa la sesión de usuario del sistema. [Evidencia de la instalación](https://github.com/joseteee05/One-OS/actions/runs/47222580261/artifacts/15783329701)
3. Verificar el recorrido desde Beta 7 con perfiles y archivos existentes. Su actualizador instala el paquete autenticado localmente y conserva la política de dependencias. Cualquier dependencia nueva requiere un recorrido de instalación comprobado antes de distribuir el navegador por ese canal.
4. Comprobar navegación, descargas, privacidad, persistencia del perfil y comportamiento de la aplicación en ventanas y con los temas admitidos por One OS.

[Matriz de requisitos](BUILD-08-REQUIREMENTS.md) · [Estado de Beta 8](BUILD-08-VALIDATION.md)
