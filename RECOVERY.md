# Recuperación de One OS

## Restablecer conservando archivos

1. Conecta una unidad externa y abre **Ajustes → Restablecimiento** desde la cuenta que deseas recuperar.
2. Cierra las aplicaciones que estén cambiando tus documentos. Elige **Crear copia en otra unidad** y selecciona una carpeta de la unidad externa montada.
3. Usa **Verificar una copia** sobre la carpeta que creó One OS. Para cuentas adicionales, crea y verifica una copia desde cada una.
4. Arranca con el USB de One OS. Revisa el disco de destino en el instalador. Desconecta la unidad de copia antes de confirmar cualquier borrado.
5. Tras reinstalar, crea las cuentas que vayas a recuperar. Conecta la unidad de copia, entra en cada cuenta y usa **Recuperar en una carpeta nueva** con su copia. One OS comprueba la copia antes de extraerla. Desde la nueva carpeta puedes volver a colocar tus documentos y los ajustes que quieras recuperar.

La copia incluye archivos y ajustes del usuario. Omite cachés, papelera, enlaces externos y volúmenes montados dentro de la carpeta personal. Las aplicaciones instaladas tienen su propio procedimiento de instalación. Protege la unidad de copia como protegerías tus documentos.

## Copiar solo una carpeta en Beta 8

En **Ajustes → Restablecimiento → Copiar una carpeta personal**, elige una carpeta de tu cuenta y una unidad externa montada. Puedes verificarla y recuperarla con los mismos controles. Las copias verificadas de Beta 8 también incluyen `installed-applications.txt`, con los paquetes APT y las aplicaciones Flatpak detectados, para ayudarte a reinstalarlos.

## Restablecer borrando todo

Arranca con el USB, abre el instalador y elige borrar el disco seleccionado. Confirma su modelo, capacidad y particiones en el resumen. Este modo elimina los datos del disco elegido.

## Recuperar el arranque

Pulsa Esc al arrancar en UEFI o mantén pulsada Mayús en BIOS para mostrar GRUB. Desde las opciones avanzadas puedes intentar arrancar un kernel anterior. En el inicio de sesión, **One OS (Recuperación gráfica)** permite iniciar con composición simplificada.
