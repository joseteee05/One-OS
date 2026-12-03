# Pruebas de One OS Beta 8 en un portátil

Este protocolo registra la compatibilidad de una unidad concreta. Anota el fabricante y modelo, el estado de Secure Boot, la versión de BIOS o UEFI, la resolución y el perfil de energía. Guarda los resultados por separado para **Live desde USB** y **sistema instalado**. Marca cada prueba como **Funciona**, **Falla**, **Pendiente** o **Sin dispositivo**.

## Arranque y disco

Verifica el archivo `SHA256SUMS.txt` del ZIP de la ISO y sigue la guía de instalación. Prueba primero en Live. Si el equipo utiliza Secure Boot y el USB no arranca, anota el mensaje y el estado del firmware. Si lo pruebas también con el equipo instalado, usa un disco de pruebas que puedas borrar con autorización. Comprueba en el instalador el tipo, tamaño e identidad de la unidad antes de confirmar. [Guía de instalación](../INSTALL.md)

| Área | Comprobación en Live y después de instalar |
|---|---|
| Arranque | Cronometra desde que confirmas el dispositivo de arranque hasta que puedes abrir Ajustes. En el sistema instalado, arranca con el USB retirado y anota si aparece el menú de arranque. |
| Almacenamiento | En **Ajustes → Dispositivos**, comprueba que detecta el SSD SATA o NVMe de prueba. En el sistema instalado, guarda y abre un archivo de prueba después de apagar y arrancar. |
| USB | Abre y copia un archivo de prueba desde una memoria USB sin datos importantes. Vuelve a abrir la copia y expulsa la memoria desde Archivos. |

## Conectividad y periféricos

| Área | Comprobación en Live y después de instalar |
|---|---|
| Wi-Fi | Activa el Wi-Fi en Ajustes, conecta a tu red y abre una web conocida. Desactiva y activa el Wi-Fi. Suspende el equipo y confirma que se reconecta al reanudar. En el sistema instalado, repite tras reiniciar para verificar que la red guardada sigue disponible. |
| Bluetooth | Empareja un ratón y un teclado si los tienes. Prueba unos auriculares Bluetooth con música y una grabación de voz. Apaga el periférico y prueba si la conexión se recupera al volver a encenderlo y después de suspender el portátil. |
| Cámara y micrófono | Abre una aplicación que use la cámara y confirma imagen. Graba y reproduce una muestra corta con el micrófono integrado y, si está disponible, con uno externo. |
| Sonido | Prueba altavoces, auriculares por cable, volumen y silencio con teclas físicas. Verifica que puedes seleccionar otra entrada y salida en **Ajustes → Sonido**. |
| Teclado y panel táctil | Escribe en One Text y prueba la distribución del teclado, clic, arrastre, clic secundario y desplazamiento con dos dedos. |
| Pantallas | Conecta un monitor por HDMI, DisplayPort o USB-C según los conectores del equipo. Comprueba detección, resolución, frecuencia, modos duplicado y extendido y recuperación al desconectarlo. |

## Gráficos y energía

| Área | Comprobación en Live y después de instalar |
|---|---|
| GPU | Anota el modelo Intel, AMD o NVIDIA y el controlador que figura en **Ajustes → Dispositivos**. Prueba el movimiento de ventanas y reproduce vídeo a pantalla completa con los perfiles Essential, Silver Glass y Ultra Glass que estén disponibles. Registra parpadeos, cuadros negros o lentitud, también con un monitor externo si lo tienes. |
| Batería y carga | Comprueba que cambia el estado al enchufar y retirar el cargador. Revisa el porcentaje, la estimación y la salud si el equipo expone esos datos. Prueba los perfiles de energía disponibles en ambos estados. |
| Brillo | Cambia el brillo con las teclas de función y desde el control de pantalla. Vuelve a comprobarlo con batería y después de reanudar. |
| Suspensión y tapa | Con el trabajo guardado, suspende primero desde el menú y luego cerrando la tapa. Prueba con batería y corriente. Tras reanudar, comprueba el desbloqueo, la pantalla, el sonido y la reconexión de Wi-Fi y Bluetooth. |

Para comparar con Beta 7, repite las mediciones en el mismo portátil, con el mismo medio de arranque, resolución, conexión de corriente y perfil. Registra tres intentos por versión e indica la mediana. Separa el tiempo de arranque de las pruebas de autonomía.

## Cómo registrar un fallo

1. Repite la acción y apunta el resultado esperado, lo que viste y si se reproduce en Live, instalado o ambos.
2. Usa **Ajustes → Dispositivos → Guardar diagnóstico**. El informe incluye versión, kernel, controladores e inventario básico. Revisa el contenido antes de compartirlo y elimina datos privados que puedan aparecer en tus notas o capturas.
3. Adjunta el informe y, si ayuda, una captura o foto del error. Incluye el porcentaje de batería, la conexión de corriente y el periférico afectado cuando influyan en el fallo.

[Estado de las pruebas de Beta 8](BUILD-08-VALIDATION.md)
