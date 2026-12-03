# Integración del navegador original de One OS

La candidata de Beta 8 se construyó con el resto del sistema mientras está pendiente el navegador original. El proyecto compilable de One Browser no apareció en los repositorios del propietario accesibles para esta revisión ni en los archivos recibidos. Firefox ESR conserva su identidad y está disponible como navegador independiente en la ISO.

## Archivos para retomar la integración

- El repositorio original o `OneBrowser-source.zip` debe incluir código, recursos, licencia, archivos de bloqueo de dependencias y pasos para compilar en Linux. Conserva el historial del repositorio independiente si está disponible.
- Un `one-browser_<versión>_amd64.deb` del proyecto original permite probar instalación y ejecución en Debian 13 x86-64. Facilita la suma SHA-256 o la firma del paquete, la versión y las dependencias del sistema.
- Los instaladores de macOS y Windows sirven como referencia visual y de comportamiento. Debian 13 necesita una compilación nativa para Linux.

## Pruebas de integración pendientes

1. Verificar el origen, la licencia, la arquitectura, la versión y las dependencias del paquete. Instalarlo en un entorno desechable de Debian 13 y comprobar el arranque y el cierre del navegador.
2. Integrar el lanzador y el icono originales, las asociaciones HTTP/HTTPS y las preferencias para elegir navegador. Probarlo en Live y en una instalación UEFI de One OS.
3. Verificar el recorrido desde Beta 7 con perfiles y archivos existentes. Su actualizador instala el paquete autenticado localmente y conserva la política de dependencias. Cualquier dependencia nueva requiere un recorrido de instalación comprobado antes de distribuir el navegador por ese canal.
4. Comprobar navegación, descargas, privacidad, persistencia del perfil y comportamiento de la aplicación en ventanas y con los temas admitidos por One OS.

[Matriz de requisitos](BUILD-08-REQUIREMENTS.md) · [Estado de Beta 8](BUILD-08-VALIDATION.md)
