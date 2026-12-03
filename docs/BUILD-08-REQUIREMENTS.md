# Matriz de requisitos de One OS Beta 8

La candidata de prueba corresponde al código `45602bc`. La evidencia de QEMU valida hardware virtual. La columna de pendientes recoge las condiciones para cerrar cada requisito. [Resultados y artefactos](BUILD-08-VALIDATION.md)

| Requisito | Estado de la candidata | Pendiente |
|---|---|---|
| 1. Auditoría | Inventario de Beta 1 a Beta 7 y base `57deceb` identificados. [Auditoría](BUILD-08-AUDIT.md) | Trazabilidad individual de todos los puntos 30/30/20 históricos. |
| 2. Silver Glass | Modos claro y oscuro, tres perfiles de efectos y nuevo fondo y dock. Comprobados en X11 virtual. | Aceleración GLX, escalado y composición en pantallas y GPU físicas. |
| 3. One Icons | 184 diseños base en cinco variantes, con SVG editables y hojas PNG. Integrados en aplicaciones, carpetas, formatos y ajustes. [Generador](../scripts/one_icons.py) | Revisar iconos proporcionados por aplicaciones externas. |
| 4. One Browser | Paquete original `2026.0.29` para `amd64` integrado en una variante cifrada de la ISO. Su lanzador abrió una página local tras instalar el sistema en QEMU. [Informe de integración](BUILD-08-BROWSER.md) | Verificar el navegador en Live, probar navegación por Internet y preparar la integración con el canal de actualización. |
| 5. One Shell | Barra, dock, lanzador, búsqueda, accesos a aplicaciones y navegación con teclado. | Vistas previas, escritorio múltiple y pruebas físicas con varios monitores. |
| 6. Ventanas | Marcos Openbox, controles a la derecha, mitades, tercios, esquinas y siempre encima. | Casos con decoraciones propias y aplicaciones de terceros. |
| 7. Ajustes | Controles conectados a los servicios del equipo, inicio automático y diagnóstico. | Completar opciones avanzadas y validar cambios de dispositivos reales. |
| 8. One Store | Instalación y desinstalación de Zim con PackageKit. Instalación, comprobación de actualización y desinstalación de GNOME Calculator con Flatpak en el mismo sistema instalado en QEMU. | Catálogo editorial, permisos y formatos adicionales. |
| 9. Aplicaciones | Editor de texto nuevo y aplicaciones Qt previas de notas, tareas, calendario, reloj, calculadora, monitor y ayuda. | Parte del catálogo nativo del encargo, formatos y compatibilidad. |
| 10. Archivos | Pestañas, historial, favoritos, búsqueda, destinos en unidades externas y renombrado múltiple con conflictos comprobados. | Etiquetas y más operaciones sobre ubicaciones remotas. |
| 11. Centro de control | Estado de radios, sonido, entrada de micrófono, apariencia y concentración. | Comprobación con dispositivos físicos y controles adicionales. |
| 12. Notificaciones, widgets y portapapeles | Avisos D-Bus y panel de widgets. Portapapeles voluntario en memoria con exclusiones y caducidad. | Más widgets, imágenes en el historial y horarios. |
| 13. Portátiles | Protocolo Live e instalado, exportación de diagnóstico e inventario PCI/USB. [Pruebas físicas](BUILD-08-HARDWARE.md) | Pruebas de Wi-Fi, Bluetooth, energía, gráficos y periféricos reales. |
| 14. Actualización 7 a 8 | Candidata de descarga verificada en QEMU con paquete auténtico. Rechazo de alteración, dos cuentas conservadas y documento tras reinicio. | Distribución por el canal de Releases y más casos de interrupción. |
| 15. Transición a 1.0 | Canal y firmante estable reservados. Orden de versiones y emparejamiento probados con datos y paquete de ensayo. | Recorrido con el futuro paquete 1.0 firmado desde su etiqueta real. |
| 16. Copia y recuperación | Copia externa verificada, selección de carpeta, inventario de software y restauración en carpeta nueva. Dos cuentas restauradas desde un disco virtual de solo lectura tras reinstalar la ISO candidata `45602bc`. [Recuperación](../RECOVERY.md) | Copia programada, cifrado y entorno independiente. |
| 17. Instalador | Calamares personalizado. Instalación a disco vacío y arranque desde él verificados con UEFI en QEMU. | Arranque seguro físico, multiboot, cifrado y esquemas de disco adicionales. |
| 18. Arranque, acceso y bloqueo | Plymouth de One OS, marca visual, configuración de GRUB y bloqueo autenticado. | Contingencias de arranque y suspensión en equipos físicos. |
| 19. Rendimiento | Comparativa de tiempo de One Shell y memoria residente en el mismo X11 virtual. [Mediciones](BUILD-08.md#medición-de-escritorio-y-resoluciones) | Arranque completo y rendimiento, consumo y autonomía físicos. |
| 20. Juegos | Accesos a clientes detectados y perfil de energía del equipo. | Compatibilidad gráfica, Steam, Proton y mediciones en juegos reales. |
| 21–22. Inteligencia y ecosistema iOne | Dependencias de modelos, servicios o proyectos independientes identificadas. | Integrar y comprobar servicios reales de identidad, sincronización y continuidad. |
| 23. Seguridad y privacidad | Verificación de origen Debian, firma del actualizador, autenticación de sesión y comprobaciones de copias. | Auditoría integral y pruebas de políticas, credenciales, firewall y recuperación adversa. |
| 24. Hardware Center | Diagnóstico exportable de kernel, PCI, USB, pantallas y red. | Equipos físicos, más sensores y pruebas de controladores. |
| 25. ISO | Paquete, informes, inventario y suma incluidos en la compilación. Tamaño similar al de Beta 7. | Reducción importante de tamaño con firmware y dependencias validados. |
| 26. Idiomas y accesibilidad | Español, inglés y partes del catalán. Escala de texto, reducción de efectos y uso con teclado. | Catalán completo, lector de pantalla y pruebas completas de contraste y escalado. |
| 27. One UI | Componentes Qt y temas compartidos. Pruebas con las ventanas de las aplicaciones principales. | Extender los componentes y revisar superficies externas. |
| 28–29. GitHub y desarrollo | Rama `beta-8`, flujos y doce hitos publicados. [Roadmap](../ROADMAP.md) | Cierre de hitos con pruebas pendientes. |
| 30. Validación visual | Más de 60 capturas de la candidata en ejecución y comparativas con Beta 7. | Capturas físicas y casos de escalado, GLX y distintos monitores. |
| 31. Validación funcional | Pruebas de escritorio, arranque, instalación, bloqueo, tienda, actualización y recuperación de la candidata registradas. | Cobertura de aplicaciones adicionales, hardware y más fallos de actualización. |
| 32–33. Aprobación y entrega | ISO de ensayo, suma, código, iconos y paquete firmado disponibles. | Promoción condicionada a la validación. |
| 34. Lanzamiento oficial | Canal estable preparado para su futuro firmante y guías de instalación y recuperación disponibles. | Sitio, publicación oficial, revisión de mantenimiento y pruebas de lanzamiento. |
