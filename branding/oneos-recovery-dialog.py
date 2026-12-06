#!/usr/bin/env python3
"""Use KDE dialogs for verified personal backups and recovery media guidance."""

import locale
from pathlib import Path
import subprocess
import sys
import tarfile

from one_recovery import create_backup, restore, verify_external


SPANISH = (locale.getlocale()[0] or '').startswith('es')


def tr(english, spanish):
    return spanish if SPANISH else english


def dialog(*arguments):
    return subprocess.run(['kdialog', '--title', tr('One OS Recovery', 'Recuperación de One OS'),
                           *arguments], capture_output=True, text=True, check=False)


def main():
    choice = dialog('--menu', tr('Choose an action.', 'Elige una acción.'),
                    'backup', tr('Back up personal data', 'Guardar datos personales'),
                    'restore', tr('Restore from a verified backup', 'Restaurar una copia verificada'),
                    'reinstall', tr('Reinstall ONE OS from the USB', 'Reinstalar ONE OS desde el USB'))
    if choice.returncode:
        return 0
    action = choice.stdout.strip()
    if action == 'reinstall':
        dialog('--msgbox', tr(
            'First save and verify your personal backup on a separate drive. Restart from the ONE OS USB and choose Install ONE OS. The installer will ask you to review and confirm any disk formats. After reinstalling, open Recovery to restore your backup.',
            'Guarda y verifica primero la copia de tus datos en otro disco. Reinicia desde el USB de ONE OS y elige Instalar ONE OS. El instalador te pedirá revisar y confirmar cualquier formateo. Tras la instalación, abre Recuperación para restaurar tu copia.'))
        return 0
    if action not in ('backup', 'restore'):
        return 1
    pick = dialog('--getexistingdirectory', '/media' if Path('/media').is_dir() else str(Path.home()))
    if pick.returncode:
        return 0
    try:
        home = Path.home().resolve()
        folder = Path(pick.stdout.strip()).resolve(strict=True)
        if action == 'backup':
            verify_external(home, folder)
            result, _ = create_backup(home, folder)
            message = tr('Verified backup saved in', 'Copia verificada guardada en')
        else:
            result = restore(folder, home)
            message = tr('Files restored in a new folder', 'Archivos restaurados en una carpeta nueva')
        dialog('--msgbox', f'{message}\n\n{result}')
    except (OSError, ValueError, tarfile.TarError, RuntimeError) as error:
        dialog('--error', str(error))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
