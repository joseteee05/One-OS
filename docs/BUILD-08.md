# One OS Native 1.0 Beta 8

Imágenes de desarrollo x86‑64 y resultados de pruebas en [GitHub Actions](https://github.com/joseteee05/One-OS/actions/workflows/build.yml?query=branch%3Abeta-8). La ISO y su archivo `SHA256SUMS.txt` se entregan juntos. El paquete `oneos-desktop_beta8.0_all.deb` y su firma se pueden distribuir aparte una vez validada la migración.

## Actualización

La Build 07 puede comprobar una actualización firmada desde **Ajustes → Actualizaciones**, o instalar un archivo local si dispone de su firma. El paquete de Beta 8 mantiene las dependencias de escritorio de Beta 7 para respetar el comportamiento de su actualizador. El canal Estable de Beta 8 reserva la versión 1.0 para la firma del flujo oficial en la etiqueta `v1.0`.

## Iconos

El programa `scripts/one_icons.py` contiene las formas SVG originales y crea los temas instalables. [Licencia](../LICENSE)

```sh
python3 scripts/one_icons.py /tmp/one-icons
/usr/bin/python3 scripts/render-one-icons.py /tmp/one-icons-gallery --png 16 32 64 256
```

La galería renderiza los SVG con Qt y conserva originales editables. La opción de PNG admite tamaños hasta 1024 px. En **Ajustes → Apariencia** se selecciona el perfil gráfico y la variante de iconos.

## Alcance actual

| Componente | Evidencia o dependencia |
|---|---|
| One Browser original | La edición con el navegador requiere su repositorio, el ZIP del proyecto o un paquete Linux verificable del propietario. |
| One Store | Catálogo y controles Qt conectados a APT/PackageKit y Flatpak. La instalación/desinstalación de APT se comprueba en un disco virtual. Flatpak y sus permisos necesitan validación en One OS instalado. |
| Portapapeles | Historial en memoria, desactivado inicialmente. Omite las marcas estándar de contenidos secretos y los recortes de archivos. |
| Gráficos | Essential reduce animaciones y desactiva el compositor al iniciar sesión. Ultra usa transparencias más intensas cuando el compositor GLX está disponible. |
| Secure Boot, multiboot, suspensión y GPU | Requieren pruebas específicas en hardware físico. |
| One ID, One Cloud, One Connect, Continuity e Intelligence | Su integración completa depende de proyectos, servicios o modelos funcionales. |
| Actualizador estable | El cliente ya comprueba canal, versión y firmante. La transición con el paquete 1.0 firmado se valida al preparar su etiqueta oficial. |

## Medición de escritorio y resoluciones

| Prueba | Beta 7 | Beta 8 |
|---|---:|---:|
| Tiempo hasta escritorio, mediana | 1.966 ms | 1.963 ms |
| Memoria residente de One Shell, mediana | 78.044 KiB | 75.728 KiB |

Tres ejecuciones alternas por versión en el mismo X11 virtual a 1280 × 720, con XRender. La medida empieza al lanzar One Shell y termina al declarar su sesión lista. No incluye el arranque del kernel ni mide la autonomía. El escritorio y sus aplicaciones principales también se abrieron en X11 a 1920 × 1080, 2560 × 1440 y 3840 × 2160.

## Validación física

Prueba los pasos primero en modo Live y repítelos después de la instalación. Anota el modelo, la conexión utilizada y qué ocurre.

1. Conecta el Wi-Fi, abre una web y confirma la reconexión después de suspender y reanudar.
2. Empareja un periférico Bluetooth y prueba la salida y el micrófono si es un auricular.
3. Prueba las teclas de brillo y sonido, el panel táctil, la cámara, la salida de vídeo y un dispositivo USB.
4. Comprueba el cierre de tapa con corriente y con batería. Guarda el trabajo antes de cada prueba.
5. Si un dispositivo falla, guarda el informe de **Ajustes → Dispositivos**. Comprueba el modelo de hardware, la versión y los pasos que reproducen el problema.

[Instalación](../INSTALL.md) · [Recuperación](../RECOVERY.md) · [Auditoría de partida](BUILD-08-AUDIT.md)
