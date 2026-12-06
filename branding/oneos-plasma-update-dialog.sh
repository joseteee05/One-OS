#!/bin/sh
set -eu

case ${LANG:-} in
    es*) title='Actualizaciones de One OS'
         package_text='Selecciona el paquete de actualización firmado'
         bundle_text='Selecciona el archivo de firma de la actualización'
         install_text='Instalar actualización'
         repair_text='Reparar una actualización interrumpida' ;;
    *)   title='One OS Updates'
         package_text='Choose the signed update package'
         bundle_text='Choose the update signature file'
         install_text='Install an update'
         repair_text='Repair an interrupted update' ;;
esac
action=$(kdialog --title "$title" --menu "$title" install "$install_text" repair "$repair_text") || exit 0
case "$action" in
    install)
        package=$(kdialog --title "$package_text" --getopenfilename "$HOME" '*.deb') || exit 0
        bundle=$(kdialog --title "$bundle_text" --getopenfilename "${package%/*}" '*.json') || exit 0
        exec konsole --noclose -e pkexec /usr/lib/oneos/maintain install "$package" "$bundle"
        ;;
    repair)
        exec konsole --noclose -e pkexec /usr/lib/oneos/maintain repair
        ;;
esac
