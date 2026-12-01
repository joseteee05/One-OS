# ONE OS — THE NEXT GENERATION OPERATING SYSTEM
## Proyecto oficial de iOne

### 1. OBJETIVO PRINCIPAL

Actúa como un equipo profesional de ingenieros de sistemas operativos, desarrolladores de kernel Linux, arquitectos de software, especialistas en hardware, expertos en ciberseguridad y diseñadores UX/UI de productos tecnológicos premium.

Tu misión es desarrollar One OS, un sistema operativo real, completamente funcional, moderno, elegante e instalable directamente en ordenadores físicos.

El resultado final obligatorio debe ser un archivo:

**OneOS-1.0-x86_64.iso**

Este archivo debe poder grabarse en una memoria USB mediante Rufus, Ventoy o balenaEtcher y arrancar directamente desde la BIOS o UEFI de un ordenador compatible.

REQUISITOS NO NEGOCIABLES:

- No crear una simulación web.
- No crear un escritorio ficticio en HTML.
- No entregar un ejecutable de Windows.
- No depender de Windows.
- No depender de máquinas virtuales para su funcionamiento.
- No entregar únicamente código fuente.
- No entregar únicamente un diseño conceptual.
- No utilizar botones decorativos o funcionalidades simuladas.
- Compilar y generar una imagen ISO real.
- Permitir la instalación permanente en un SSD, HDD o NVMe.
- Utilizar máquinas virtuales exclusivamente para realizar pruebas durante el desarrollo.

### 2. IDENTIDAD CORPORATIVA

- Empresa desarrolladora: iOne.
- Sistema operativo: One OS.
- Versión: 1.0 Developer Preview.
- Interfaz gráfica: One UI.
- Ecosistema: One Ecosystem.
- Arquitectura: x86-64.
- Filosofía: innovación, privacidad, rendimiento, simplicidad y diseño premium.

Personalizar completamente la identidad visual del sistema, respetando las licencias y atribuciones del software de código abierto.

### 3. ARQUITECTURA TECNOLÓGICA

Construir One OS utilizando:

- Linux Kernel.
- Debian Stable.
- KDE Plasma.
- KWin.
- Qt 6.
- QML.
- C++.
- Rust.
- Python.
- Bash.
- Wayland.
- X11 como alternativa de compatibilidad.
- Systemd.
- NetworkManager.
- PipeWire.
- Mesa.
- GRUB.
- UEFI.
- Plymouth.
- Calamares.
- APT.
- Flatpak.
- Debian live-build.
- SquashFS.
- Initramfs.

Seleccionar versiones estables, mantenidas y compatibles entre sí.

Aprovechar componentes existentes cuando aporten estabilidad, seguridad y rendimiento.

### 4. REQUISITOS DE HARDWARE

Diseñar el sistema para funcionar inicialmente en ordenadores con procesadores Intel y AMD de 64 bits.

Requisitos mínimos objetivo:

- Procesador de dos núcleos.
- 4 GB de RAM.
- 32 GB de almacenamiento.
- Tarjeta gráfica compatible con Linux.
- Pantalla de 1280 × 720 píxeles.
- Firmware UEFI o BIOS compatible.

Requisitos recomendados:

- Procesador Intel Core i5 o AMD Ryzen 5.
- 8-16 GB de RAM.
- SSD de 128 GB o superior.
- Pantalla Full HD o superior.
- Aceleración gráfica por hardware.

Estos requisitos deberán verificarse mediante pruebas reales.

### 5. COMPATIBILIDAD CON HARDWARE

Incorporar controladores y firmware redistribuible para:

- Procesadores Intel.
- Procesadores AMD.
- Gráficos Intel.
- Gráficos AMD Radeon.
- NVIDIA, mediante controladores compatibles.
- Discos SSD.
- Discos HDD.
- Unidades NVMe.
- USB 2.0, 3.0 y posteriores.
- Ethernet.
- Wi-Fi.
- Bluetooth.
- Cámaras web.
- Micrófonos.
- Altavoces.
- Auriculares.
- Teclados.
- Ratones.
- Touchpads.
- Pantallas externas.
- Impresoras compatibles.
- Baterías de portátiles.

Implementar detección automática de hardware y mostrar claramente cualquier componente no compatible.

### 6. IMAGEN ISO ARRANCABLE

Generar una imagen ISO híbrida real mediante Debian live-build.

Debe contener:

- Kernel Linux.
- Initramfs.
- Sistema raíz.
- Sistema de archivos SquashFS.
- Gestor de arranque GRUB.
- Entorno gráfico completo.
- Instalador nativo.
- Aplicaciones esenciales.
- Controladores.
- Firmware.
- Herramientas de diagnóstico.
- Herramientas de recuperación.

La ISO debe admitir:

- Arranque UEFI.
- Arranque BIOS Legacy cuando sea viable.
- Secure Boot cuando exista una cadena de confianza válida.
- Modo Live.
- Instalación permanente.
- Instalación sin conexión para los componentes incluidos.
- Recuperación del sistema.
- Arranque en modo seguro.

No desactivar mecanismos de seguridad automáticamente.

### 7. PANTALLA DE ARRANQUE

Crear una experiencia de arranque propia utilizando GRUB y Plymouth.

Menú inicial:

- Try One OS.
- Install One OS.
- Safe Graphics Mode.
- Recovery Mode.
- Hardware Diagnostics.
- Shut Down.

Después del menú de arranque, mostrar una animación minimalista con el logotipo original de iOne y una barra de progreso elegante.

Evitar mostrar mensajes técnicos innecesarios durante el arranque normal, manteniendo un modo de diagnóstico accesible.

### 8. INSTALADOR GRÁFICO — ONE INSTALLER

Personalizar Calamares para desarrollar un instalador completamente integrado con la identidad visual de One OS.

Pantallas:

1. Bienvenida.
2. Selección de idioma.
3. País y región.
4. Zona horaria.
5. Distribución del teclado.
6. Conexión a Internet.
7. Detección de hardware.
8. Selección del disco.
9. Tipo de instalación.
10. Particionado.
11. Cifrado.
12. Creación de usuario.
13. Contraseña.
14. Nombre del ordenador.
15. Preferencias de privacidad.
16. Resumen.
17. Progreso de instalación.
18. Instalación completada.
19. Reinicio.

Opciones de instalación:

- Reemplazar el sistema operativo existente.
- Instalar junto a Windows.
- Instalar junto a otra distribución Linux.
- Particionado manual.
- Instalación en un disco independiente.
- Cifrado mediante LUKS.

Proteger los datos existentes y exigir confirmación explícita antes de cualquier operación destructiva.

Al finalizar, el ordenador deberá arrancar directamente One OS desde el almacenamiento interno sin necesitar el USB.

### 9. CONFIGURACIÓN INICIAL — ONE SETUP

Durante el primer arranque, mostrar un asistente premium de configuración.

Incluir:

- Bienvenida animada.
- Idioma.
- Región.
- Conexión Wi-Fi.
- Cuenta local.
- Configuración opcional de cuenta iOne, únicamente si existe un servicio real.
- Privacidad.
- Tema claro u oscuro.
- Color de acento.
- Configuración del Dock.
- Accesibilidad.
- Actualizaciones.
- Tutorial interactivo.
- Pantalla final de bienvenida.

Permitir utilizar completamente el sistema sin crear una cuenta online.

### 10. ONE UI — DISEÑO VISUAL

Diseñar una interfaz gráfica de nueva generación inspirada en la filosofía de diseño de Apple y Liquid Glass, pero con identidad original.

Utilizar:

- Cristal translúcido.
- Desenfoque dinámico.
- Refracciones visuales cuando sean técnicamente viables.
- Transparencias adaptativas.
- Reflejos naturales.
- Iluminación ambiental.
- Sombras suaves.
- Esquinas redondeadas.
- Animaciones fluidas.
- Profundidad visual.
- Iconografía original.
- Tipografía moderna.
- Materiales visuales coherentes.

Paleta predominante:

- Blanco.
- Negro.
- Gris.
- Plata.
- Tonos neutros.
- Colores de acento configurables.

Evitar:

- Exceso de azul.
- Estética futurista exagerada.
- Diseños amateur.
- Interfaces propias de páginas web.
- Apariencia predeterminada de Debian o KDE sin personalizar.
- Efectos gráficos que perjudiquen excesivamente el rendimiento.

El resultado debe parecer un sistema operativo premium de una gran compañía tecnológica.

### 11. ESCRITORIO

Desarrollar un escritorio completo que incluya:

- Barra superior.
- Dock flotante.
- Widgets interactivos.
- Archivos y carpetas.
- Papelera.
- Menú contextual.
- Fondos dinámicos.
- Escritorios virtuales.
- Buscador global.
- Centro de control.
- Centro de notificaciones.
- Menú de aplicaciones.
- Arrastrar y soltar.
- Personalización completa.
- Compatibilidad con múltiples monitores.

### 12. ONE DOCK

Crear un Dock flotante con estética Liquid Glass.

Funciones:

- Aplicaciones favoritas.
- Aplicaciones abiertas.
- Indicadores de actividad.
- Ampliación de iconos al pasar el ratón.
- Animaciones de apertura.
- Previsualización de ventanas.
- Separadores.
- Carpetas.
- Archivos recientes.
- Papelera.
- Descargas.
- Ocultación automática.
- Posición configurable.
- Tamaño configurable.
- Menús contextuales.
- Transparencia adaptativa.

### 13. BARRA SUPERIOR

Incorporar:

- Logotipo de iOne.
- Menú principal.
- Aplicación activa.
- Fecha.
- Hora.
- Wi-Fi.
- Bluetooth.
- Volumen.
- Batería.
- Notificaciones.
- Buscador.
- Centro de control.
- Perfil de usuario.

Menú de iOne:

- Acerca de One OS.
- Configuración del sistema.
- One Store.
- Aplicaciones recientes.
- Forzar salida.
- Suspender.
- Reiniciar.
- Apagar.
- Cerrar sesión.

### 14. GESTOR DE VENTANAS

Personalizar KWin para ofrecer:

- Apertura y cierre animados.
- Minimización.
- Maximización.
- Pantalla completa.
- Redimensionamiento.
- Ajuste inteligente.
- División de pantalla.
- Organización en cuadrículas.
- Escritorios virtuales.
- Vista de todas las ventanas.
- Cambio rápido entre aplicaciones.
- Agrupación de ventanas cuando sea viable.
- Gestión de múltiples monitores.
- Escalado HiDPI.
- Frecuencias de actualización compatibles.

### 15. ONE CONTROL CENTER

Crear un centro de control desplegable con diseño translúcido.

Controles reales:

- Wi-Fi.
- Bluetooth.
- Ethernet.
- Modo avión.
- Volumen.
- Brillo.
- Dispositivos de audio.
- Modo oscuro.
- Concentración.
- Ahorro de batería.
- Rendimiento.
- Grabación de pantalla.
- Captura de pantalla.
- Accesibilidad.

### 16. ONE SEARCH

Crear un buscador universal integrado.

Permitir buscar:

- Aplicaciones.
- Archivos.
- Documentos.
- Carpetas.
- Imágenes.
- Configuraciones.
- Acciones del sistema.
- Resultados web opcionales.

Incorporar calculadora, conversor de unidades, historial configurable, indexación local y acciones rápidas.

### 17. ONE FILES

Desarrollar un explorador de archivos moderno y funcional.

Incluir:

- Pestañas.
- Favoritos.
- Archivos recientes.
- Descargas.
- Documentos.
- Imágenes.
- Vídeos.
- Música.
- Discos internos.
- Dispositivos USB.
- Papelera.
- Búsqueda.
- Vista previa.
- Vista de lista.
- Vista de cuadrícula.
- Vista por columnas.
- Compresión.
- Descompresión.
- Permisos.
- Propiedades.
- Compartición de archivos.
- Renombrado múltiple.
- Conexiones de red.

### 18. ONE SETTINGS

Desarrollar una aplicación centralizada de configuración.

Apartados:

- Cuenta.
- Wi-Fi.
- Bluetooth.
- Red.
- Pantalla.
- Sonido.
- Personalización.
- Escritorio.
- Dock.
- Notificaciones.
- Privacidad.
- Seguridad.
- Aplicaciones.
- Almacenamiento.
- Batería.
- Rendimiento.
- Accesibilidad.
- Idioma.
- Región.
- Teclado.
- Ratón.
- Touchpad.
- Impresoras.
- Usuarios.
- Actualizaciones.
- Copias de seguridad.
- Recuperación.
- Información del sistema.

Todos los controles deben interactuar con servicios reales del sistema operativo.

### 19. ONE BROWSER

Integrar One Browser como navegador oficial utilizando un motor mantenido, como Chromium.

Funciones:

- Navegación web real.
- Pestañas.
- Favoritos.
- Historial.
- Descargas.
- Navegación privada.
- Gestor de contraseñas seguro.
- Perfiles.
- Extensiones compatibles.
- Traducción cuando esté disponible.
- Permisos de sitios web.
- Protección contra rastreadores.
- Modo lectura.
- Pantalla completa.
- Diseño Liquid Glass.
- Sincronización únicamente si existe un servicio funcional y seguro.

Mantener actualizado el motor de navegación para corregir vulnerabilidades.

### 20. ONE STORE

Desarrollar una tienda de aplicaciones funcional basada en Flatpak y los repositorios compatibles.

Funciones:

- Buscar aplicaciones.
- Categorías.
- Aplicaciones destacadas.
- Fichas de aplicaciones.
- Capturas.
- Información del desarrollador.
- Instalación.
- Desinstalación.
- Actualizaciones.
- Permisos.
- Aplicaciones instaladas.
- Gestión de repositorios.

No inventar valoraciones, descargas ni aplicaciones inexistentes.

### 21. APLICACIONES NATIVAS

Incluir aplicaciones reales, propias o adaptadas de proyectos de código abierto:

- One Browser.
- One Files.
- One Settings.
- One Store.
- One Photos.
- One Music.
- One Video.
- One Notes.
- One Calendar.
- One Mail.
- One Contacts.
- One Calculator.
- One Clock.
- One Weather.
- One Camera.
- One Recorder.
- One Terminal.
- One Monitor.
- One Documents.
- One Archive.
- One Screenshot.
- One Disk Utility.
- One Update.
- One Backup.
- One Recovery.
- One Help.

Las aplicaciones que requieran servicios externos deberán permitir configurarlos correctamente.

### 22. ONE GAMING

Incorporar compatibilidad con videojuegos mediante tecnologías existentes:

- Steam.
- Proton.
- Wine.
- Vulkan.
- Mesa.
- GameMode.
- Controladores gráficos compatibles.
- Mandos USB y Bluetooth.
- Perfil de rendimiento para videojuegos.
- Monitorización de FPS cuando sea compatible.

No garantizar compatibilidad universal con videojuegos de Windows ni sistemas antitrampas.

### 23. ONE AI

Preparar una arquitectura modular para integrar un asistente de inteligencia artificial.

Funciones potenciales:

- Búsqueda inteligente.
- Ayuda sobre el sistema.
- Asistencia en configuración.
- Análisis de documentos.
- Generación de texto.
- Resumen de contenido.
- Acciones del sistema con confirmación.

Permitir proveedores configurables y modelos locales compatibles.

No simular respuestas de inteligencia artificial ni incluir claves API privadas.

### 24. ONE UPDATE

Desarrollar un sistema de actualizaciones fiable.

Incluir:

- Actualizaciones de seguridad.
- Actualizaciones del kernel.
- Actualizaciones de aplicaciones.
- Actualizaciones del sistema.
- Historial.
- Notificaciones.
- Descargas verificadas.
- Repositorios firmados.
- Canales Stable, Beta y Developer cuando existan.
- Restauración de versiones cuando esté implementada y probada.

No inventar servidores de iOne ni servicios de actualización inexistentes.

### 25. SEGURIDAD Y PRIVACIDAD

Implementar:

- Separación de privilegios.
- Polkit.
- Firewall.
- Cifrado de disco LUKS.
- AppArmor.
- Actualizaciones de seguridad.
- Verificación de paquetes.
- Gestión segura de contraseñas.
- Permisos de aplicaciones.
- Bloqueo automático.
- Gestión de usuarios.
- Registros de seguridad.
- Control de acceso a dispositivos.
- Configuración de privacidad.
- Telemetría desactivada por defecto.

Mantener las protecciones de seguridad de Linux y evitar ejecutar aplicaciones gráficas como administrador innecesariamente.

### 26. ONE RECOVERY

Incorporar herramientas de recuperación:

- Reparación del arranque.
- Diagnóstico del almacenamiento.
- Comprobación del sistema de archivos.
- Registros de errores.
- Acceso a terminal.
- Recuperación de archivos.
- Restauración de copias de seguridad.
- Modo gráfico seguro.
- Reinstalación.
- Restablecimiento del sistema con confirmación.

### 27. PANTALLA DE BLOQUEO

Diseñar una pantalla premium con:

- Fondo dinámico.
- Fecha y hora.
- Usuario.
- Contraseña.
- Indicadores de conexión.
- Batería.
- Accesibilidad.
- Opciones de suspensión.
- Reinicio.
- Apagado.
- Animaciones suaves.

Integrar autenticación biométrica únicamente en hardware compatible.

### 28. RENDIMIENTO

Optimizar:

- Tiempo de arranque.
- Consumo de RAM.
- Uso de CPU.
- Aceleración gráfica.
- Gestión de procesos.
- Consumo energético.
- Suspensión.
- Gestión de batería.
- Animaciones.
- Servicios en segundo plano.
- Temperaturas.
- Fluidez de la interfaz.

Incorporar modos de rendimiento:

- Ahorro energético.
- Equilibrado.
- Alto rendimiento.
- Modo gráfico reducido.

### 29. IDIOMAS Y ACCESIBILIDAD

Incluir inicialmente:

- Español.
- Catalán.
- Inglés.
- Francés.
- Alemán.
- Italiano.
- Portugués.

Implementar:

- Lector de pantalla.
- Alto contraste.
- Ampliación.
- Tamaño de texto.
- Navegación por teclado.
- Reducción de movimiento.
- Filtros de color.
- Teclado en pantalla.

### 30. ESTRUCTURA DEL PROYECTO

Organizar el código fuente de forma profesional:

- /build
- /kernel-config
- /live-build
- /packages
- /desktop
- /one-ui
- /applications
- /installer
- /boot
- /branding
- /wallpapers
- /icons
- /sounds
- /translations
- /security
- /recovery
- /tests
- /scripts
- /documentation
- /dist

Crear scripts automatizados para descargar dependencias, construir los paquetes, preparar el sistema de archivos y generar la imagen ISO.

El proceso de compilación debe ser reproducible.

### 31. COMPILACIÓN REAL

No limitarse a describir cómo se desarrollaría el sistema.

Ejecutar realmente:

1. Preparación del entorno de compilación Linux.
2. Instalación de herramientas.
3. Configuración de Debian live-build.
4. Selección de paquetes.
5. Preparación del sistema raíz.
6. Instalación del entorno gráfico.
7. Integración de One UI.
8. Personalización de aplicaciones.
9. Integración de Calamares.
10. Configuración de GRUB.
11. Generación de Initramfs.
12. Creación de SquashFS.
13. Generación de la ISO híbrida.
14. Verificación de integridad.
15. Pruebas de arranque.
16. Corrección de errores.
17. Compilación definitiva.

Utilizar una máquina Linux o un entorno CI con los permisos, almacenamiento y conectividad necesarios.

Si el entorno actual no permite compilar una ISO, entregar un proyecto completo con scripts de construcción y una configuración CI capaz de producirla. No inventar archivos binarios ni afirmar que se ha compilado algo que no existe.

### 32. PRUEBAS OBLIGATORIAS

Verificar:

- Arranque UEFI.
- Arranque BIOS cuando esté implementado.
- Carga del kernel.
- Modo Live.
- Entorno gráfico.
- Instalación en disco virtual de pruebas.
- Reinicio tras la instalación.
- Persistencia de archivos.
- Creación de usuarios.
- Conexión a Internet.
- Sonido.
- Instalación de aplicaciones.
- Actualizaciones.
- Apagado.
- Reinicio.
- Recuperación.
- Integridad de la ISO.

Realizar posteriormente pruebas en hardware físico Intel y AMD antes de declarar compatibilidad real con esos equipos.

Documentar todas las funcionalidades que no hayan podido verificarse.

### 33. ARCHIVOS FINALES

Entregar:

- OneOS-1.0-x86_64.iso
- OneOS-Recovery-x86_64.iso
- OneOS-Source.zip
- SHA256SUMS.txt
- README.md
- INSTALL.md
- LICENSES.md
- BUILD.md
- TEST-REPORT.md
- CHANGELOG.md

La imagen ISO principal debe ser el producto prioritario.

### 34. CRITERIOS DE ACEPTACIÓN

El proyecto únicamente podrá considerarse una versión instalable cuando:

- Exista una imagen ISO real.
- La imagen arranque.
- El instalador funcione.
- Pueda instalarse en un disco de pruebas.
- El sistema arranque después de instalarse.
- Los datos sean persistentes.
- Las aplicaciones esenciales funcionen.
- No existan funcionalidades simuladas presentadas como reales.

### INSTRUCCIÓN FINAL

Desarrolla One OS como un proyecto real de ingeniería de sistemas operativos.

Prioriza obtener una primera ISO estable, arrancable e instalable antes de incorporar funcionalidades avanzadas.

No entregues solamente una explicación, una maqueta, imágenes, una interfaz web ni fragmentos de código.

Construye, compila, prueba y entrega el sistema operativo.

El objetivo final es introducir una memoria USB en un ordenador físico, encenderlo, instalar One OS y utilizarlo como sistema operativo independiente.

**ARCHIVO PRINCIPAL OBLIGATORIO: OneOS-1.0-x86_64.iso**