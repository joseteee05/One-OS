"""Client and privileged installer for authenticated One OS updates."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

REPOSITORY = 'joseteee05/One-OS'
PACKAGES = 'oneos-desktop'
ASSET = re.compile(r'oneos-desktop_(beta[1-9][0-9]*\.[0-9]+)_all\.deb\Z')
VERSION = re.compile(r'1\.0~beta[1-9][0-9]*\.[0-9]+\Z')
IDENTITY = r'^https://github\.com/joseteee05/One-OS/\.github/workflows/build\.yml@refs/heads/beta-[1-9][0-9]*$'
STABLE_IDENTITY = 'https://github.com/joseteee05/One-OS/.github/workflows/build.yml@refs/tags/v1.0'
STABLE_VERSION = '1.0'
STABLE_ASSET = 'oneos-desktop_1.0_all.deb'
PLASMA_RELEASE = Path('/etc/oneos-plasma-release')
PLASMA_PACKAGE = 'oneos-desktop-plasma'
PLASMA_VERSION = re.compile(r'12\.\d+(?:\.\d+)?\Z')
PLASMA_IDENTITY = 'https://github.com/joseteee05/One-OS/.github/workflows/pear-prototype.yml@refs/heads/one-os-12.0-pear'
STATE = Path('/var/lib/oneos/updates')
INITIAL_PACKAGE = Path('/usr/share/oneos-release/initial-package.deb')
BOOT_CONFIG = Path('/boot/grub/grub.cfg')
MAX_PACKAGE = 128 * 1024 * 1024
MAX_BUNDLE = 1024 * 1024
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C.UTF-8', 'HOME': '/root', 'DEBIAN_FRONTEND': 'noninteractive'}


def run(*arguments, capture=False, **kwargs):
    return subprocess.run(arguments, check=True, text=True, env=ENV,
                          capture_output=capture, **kwargs)


def installed_version():
    package = PLASMA_PACKAGE if PLASMA_RELEASE.is_file() else PACKAGES
    result = subprocess.run(('/usr/bin/dpkg-query', '-W', '-f=${db:Status-Status} ${Version}', package),
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False)
    status, _, version = result.stdout.partition(' ')
    return version.strip() if status == 'installed' else ''


def is_newer(version, installed):
    return bool(installed) and subprocess.run(
        ('/usr/bin/dpkg', '--compare-versions', version, 'gt', installed), check=False).returncode == 0


def is_live():
    return bool({'boot=live', 'boot=casper'} & set(Path('/proc/cmdline').read_text().split()))


def copy_regular(source, destination, limit):
    descriptor = os.open(source, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as original:
        info = os.fstat(original.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= limit:
            raise ValueError('Invalid update file')
        with destination.open('xb') as secured:
            remaining = info.st_size
            while remaining:
                chunk = original.read(min(remaining, 1024 * 1024))
                if not chunk:
                    raise ValueError('Update file changed during import')
                secured.write(chunk)
                remaining -= len(chunk)


def verify(package, bundle):
    verifier = '/usr/lib/oneos/cosign' if PLASMA_RELEASE.is_file() else '/usr/bin/cosign'
    arguments = (verifier, 'verify-blob', '--bundle', str(bundle),
                 '--certificate-oidc-issuer', 'https://token.actions.githubusercontent.com')
    if PLASMA_RELEASE.is_file():
        run(*arguments, '--certificate-identity', PLASMA_IDENTITY, str(package), timeout=180)
        return 'plasma'
    try:
        run(*arguments, '--certificate-identity-regexp', IDENTITY, str(package), timeout=180)
        return 'beta'
    except subprocess.CalledProcessError:
        run(*arguments, '--certificate-identity', STABLE_IDENTITY, str(package), timeout=180)
        return 'stable'


def accepts_upgrade(name, version, current, signer):
    if PLASMA_RELEASE.is_file():
        return (signer == 'plasma' and name == PLASMA_PACKAGE and PLASMA_VERSION.fullmatch(version) is not None
                and is_newer(version, current))
    if name != PACKAGES or not is_newer(version, current):
        return False
    if signer == 'beta':
        return version != STABLE_VERSION and VERSION.fullmatch(version) is not None
    return signer == 'stable' and version == STABLE_VERSION


def read_history():
    try:
        log = json.loads((STATE / 'history.json').read_text())
        return log if isinstance(log, list) else []
    except (OSError, ValueError):
        return []


def boot_id():
    try:
        return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    except OSError:
        return ''


def reboot_pending():
    return any(row.get('status') == 'installed' and row.get('boot') == boot_id() and boot_id()
               for row in read_history()[-4:])


def snapshot_if_supported(version):
    if not Path('/usr/bin/btrfs').exists():
        return None
    filesystem = run('/usr/bin/findmnt', '-n', '-o', 'FSTYPE', '--target', '/', capture=True).stdout.strip()
    if filesystem != 'btrfs':
        return None
    parent = Path('/.oneos-snapshots')
    parent.mkdir(mode=0o700, exist_ok=True)
    if parent.is_symlink() or parent.stat().st_uid != 0:
        raise ValueError('Unsafe directory for system snapshots')
    destination = parent / f'before-{version}'
    if destination.exists():
        return str(destination)
    result = subprocess.run(('/usr/bin/btrfs', 'subvolume', 'snapshot', '-r', '/', str(destination)),
                            check=False, env=ENV, capture_output=True, text=True, timeout=30)
    # A top-level Btrfs filesystem cannot be snapshotted. Recovery still has the configuration archive.
    return str(destination) if result.returncode == 0 else None


def record(previous, version, status, snapshot=None):
    filename = STATE / 'history.json'
    log = read_history()[-19:]
    log.append({'time': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                'previous': previous, 'version': version, 'status': status, 'boot': boot_id(),
                'snapshot': snapshot})
    with tempfile.NamedTemporaryFile(mode='w', dir=STATE, delete=False) as output:
        json.dump(log, output, indent=2)
        os.fchmod(output.fileno(), 0o644)
        output.flush()
        os.fsync(output.fileno())
    os.replace(output.name, filename)
    descriptor = os.open(STATE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def require_installed(*, allow_incomplete=False):
    if os.geteuid() != 0 or is_live():
        raise PermissionError('An installed One OS session and administrator authentication are required')
    package = PLASMA_PACKAGE if PLASMA_RELEASE.is_file() else PACKAGES
    if not installed_version() and not (allow_incomplete and Path(f'/var/lib/dpkg/info/{package}.list').is_file()):
        raise ValueError('This installation has no One OS update channel')
    STATE.mkdir(mode=0o755, parents=True, exist_ok=True)


def package_version(package):
    return run('/usr/bin/dpkg-deb', '-f', package, 'Version', capture=True).stdout.strip()


def hash_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def remember_package(package, version):
    if not PLASMA_VERSION.fullmatch(version):
        raise ValueError('Invalid One OS release number')
    cache = STATE / 'packages'
    cache.mkdir(mode=0o755, exist_ok=True)
    package_path = cache / f'{version}.deb'
    digest_path = cache / f'{version}.sha256'
    with tempfile.TemporaryDirectory(dir=cache) as directory:
        temporary = Path(directory) / 'package.deb'
        copy_regular(package, temporary, MAX_PACKAGE)
        name = run('/usr/bin/dpkg-deb', '-f', temporary, 'Package', capture=True).stdout.strip()
        if name != PLASMA_PACKAGE or package_version(temporary) != version:
            raise ValueError('The recovery archive does not match One OS')
        digest = Path(directory) / 'sha256'
        digest.write_text(hash_file(temporary) + '\n')
        temporary.chmod(0o644)
        digest.chmod(0o644)
        os.replace(temporary, package_path)
        os.replace(digest, digest_path)


def cached_package(version):
    if not PLASMA_VERSION.fullmatch(version):
        raise ValueError('Invalid One OS release number')
    cache = STATE / 'packages'
    package = cache / f'{version}.deb'
    digest = cache / f'{version}.sha256'
    if not package.is_file() or not digest.is_file() or hash_file(package) != digest.read_text().strip():
        raise ValueError(f'The verified recovery package for {version} is unavailable')
    return package


def apply_package(package, directory, *, downgrade=False):
    # APT validates dependencies under its own lock. The transaction has no online sources
    # and preserves locally edited conffiles, including the display manager configuration.
    sources = directory / 'sources.list'
    sources.touch()
    package.chmod(0o644)
    directory.chmod(0o711)  # APT's _apt user may read the authenticated package.
    run('/usr/bin/apt-get', '-y', '--no-remove', *(['--allow-downgrades'] if downgrade else []),
        '-o', f'Dir::Etc::sourcelist={sources}', '-o', 'Dir::Etc::sourceparts=-',
        '-o', 'Dir::Cache::pkgcache=', '-o', 'Dir::Cache::srcpkgcache=',
        '-o', 'Dpkg::Options::=--force-confdef', '-o', 'Dpkg::Options::=--force-confold',
        '-o', 'DPkg::Lock::Timeout=15', 'install', str(package), stdin=subprocess.DEVNULL)


def rollback_candidate():
    for event in reversed(read_history()):
        if event.get('status') == 'rolled-back':
            break
        if event.get('status') in {'installing', 'installed', 'interrupted'}:
            return event
    return None


def rollback():
    require_installed(allow_incomplete=True)
    if not PLASMA_RELEASE.is_file():
        raise ValueError('Package rollback requires One OS 12')
    with (STATE / 'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        event = rollback_candidate()
        if not event or not event.get('previous'):
            raise ValueError('There is no One OS package update to undo')
        current, previous = installed_version(), event['previous']
        if current == previous:
            raise ValueError('The previous One OS version is already installed')
        if current and current != event['version']:
            raise ValueError('The installed version no longer matches the recorded transaction')
        package = cached_package(previous)
        if run('/usr/bin/dpkg', '--audit', capture=True).stdout.strip():
            run('/usr/bin/dpkg', '--force-confdef', '--force-confold', '--configure', '-a',
                stdin=subprocess.DEVNULL)
        with tempfile.TemporaryDirectory(prefix='rollback-', dir=STATE) as folder:
            staging = Path(folder)
            local = staging / package.name
            copy_regular(package, local, MAX_PACKAGE)
            apply_package(local, staging, downgrade=True)
        if installed_version() != previous:
            raise ValueError('The previous version did not finish configuring')
        record(event['version'], previous, 'rolled-back')


def set_boot_entry_once(operation):
    require_installed()
    if operation not in {'accelerated', 'oneos-rollback'}:
        raise ValueError('Unknown One OS boot operation')
    # Use the generated entry ID because a translated title is not stable.
    matching = re.findall(r"['\"](gnulinux-[^'\"]+-" + operation + r"-([^'\"]+))['\"]",
                          BOOT_CONFIG.read_text())
    if not matching:
        raise ValueError('This One OS boot entry is unavailable')
    entry, device_id = matching[0]
    selection = f'gnulinux-advanced-{device_id}>{entry}'
    run('/usr/sbin/grub-reboot', selection, timeout=30)
    pending = run('/usr/bin/grub-editenv', '/boot/grub/grubenv', 'list', capture=True, timeout=15).stdout
    if f'next_entry={selection}' not in pending.splitlines():
        raise ValueError('The bootloader did not persist the one-time selection')


def repair_boot_menu():
    require_installed(allow_incomplete=True)
    if not BOOT_CONFIG.is_file() or not list(Path('/boot').glob('vmlinuz-*')):
        raise ValueError('The existing One OS kernel and GRUB installation must be mounted')
    run('/usr/sbin/update-grub', timeout=120)
    run('/usr/bin/grub-script-check', str(BOOT_CONFIG), timeout=15)


def install(source, signature):
    require_installed()
    with (STATE / 'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = installed_version()
        if run('/usr/bin/dpkg', '--audit', capture=True).stdout.strip():
            raise ValueError('Package configuration is incomplete. Repair it before retrying.')
        if shutil.disk_usage(STATE).free < MAX_PACKAGE * 3:
            raise ValueError('At least 384 MiB of free space is required for this update')
        with tempfile.TemporaryDirectory(prefix='staging-', dir=STATE) as folder:
            package = Path(folder) / 'oneos-desktop.deb'
            bundle = Path(folder) / 'release.sigstore.json'
            copy_regular(source, package, MAX_PACKAGE)
            copy_regular(signature, bundle, MAX_BUNDLE)
            signer = verify(package, bundle)
            name = run('/usr/bin/dpkg-deb', '-f', package, 'Package', capture=True).stdout.strip()
            version = package_version(package)
            if not accepts_upgrade(name, version, current, signer):
                raise ValueError('This signed package does not upgrade this One OS installation')
            configuration = [str(path) for path in (
                Path('/etc/default/oneos-boot'), Path('/etc/default/grub.d/60-oneos-splash.cfg'),
                Path('/etc/sddm.conf.d/99-oneos-session.conf')) if path.is_file()]
            if configuration:
                archive = Path(folder) / 'configuration.tar'
                run('/usr/bin/tar', '-cf', archive, *(path.lstrip('/') for path in configuration), cwd='/')
                archive.chmod(0o600)
                os.replace(archive, STATE / 'previous-configuration.tar')
            snapshot = snapshot_if_supported(current)
            if signer == 'plasma':
                # The ISO seeds its own package. Each successful import then becomes a
                # candidate for rolling back the next update.
                if INITIAL_PACKAGE.is_file() and package_version(INITIAL_PACKAGE) == current:
                    remember_package(INITIAL_PACKAGE, current)
                remember_package(package, version)
            record(current, version, 'installing', snapshot)
            try:
                apply_package(package, Path(folder))
                if installed_version() != version:
                    raise ValueError('The installed version did not change')
            except (OSError, subprocess.SubprocessError, ValueError):
                record(current, version, 'interrupted')
                raise
            record(current, version, 'installed', snapshot)


def repair():
    require_installed(allow_incomplete=True)
    with (STATE / 'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = installed_version()
        run('/usr/bin/dpkg', '--force-confdef', '--force-confold', '--configure', '-a',
            stdin=subprocess.DEVNULL)
        record(before, installed_version(), 'repaired')


def release_version(tag, name):
    if tag == 'v1.0' and name == STABLE_ASSET:
        return STABLE_VERSION, 'stable'
    match = ASSET.fullmatch(name)
    if match:
        build = int(match[1].removeprefix('beta').split('.', 1)[0])
        if tag == f'v1.0-b{build:02d}':
            return f'1.0~{match[1]}', 'beta'
    return None


def select_release(entries, current, channel):
    selected = None
    for entry in entries:
        tag = entry.get('tag_name', '')
        if entry.get('draft') or (channel == 'stable' and entry.get('prerelease')):
            continue
        assets = {asset['name'] for asset in entry.get('assets', ()) if asset.get('state') == 'uploaded'}
        for name in assets:
            release = release_version(tag, name)
            if not release or release[1] != channel or name + '.sigstore.json' not in assets:
                continue
            version = release[0]
            if is_newer(version, selected[2] if selected else current):
                selected = (tag, name, version)
    return selected


def releases(channel='beta'):
    request = subprocess.run(('curl', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
                              '--max-time', '25', '--max-filesize', '4194304',
                              f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=20'),
                             check=True, capture_output=True, text=True)
    return select_release(json.loads(request.stdout), installed_version(), channel)


def download(tag, name):
    if not release_version(tag, name):
        raise ValueError('Unknown One OS release')
    cache = Path.home() / '.cache/oneos/updates' / tag
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    for filename, limit in ((name, MAX_PACKAGE), (name + '.sigstore.json', MAX_BUNDLE)):
        destination = cache / filename
        partial = destination.with_suffix(destination.suffix + '.part')
        if destination.is_file():
            continue
        url = f'https://github.com/{REPOSITORY}/releases/download/{tag}/{filename}'
        subprocess.run(('curl', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
                        '--max-time', '300', '--max-filesize', str(limit), '--retry', '2',
                        '--continue-at', '-', '--output', str(partial), url), check=True)
        partial.replace(destination)
    return cache / name, cache / (name + '.sigstore.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation', required=True)
    update = commands.add_parser('install')
    update.add_argument('package')
    update.add_argument('bundle')
    commands.add_parser('repair')
    commands.add_parser('rollback')
    commands.add_parser('graphics-once')
    commands.add_parser('rollback-once')
    commands.add_parser('repair-boot-menu')
    check = commands.add_parser('check')
    check.add_argument('--channel', choices=('beta', 'stable'), default='beta')
    fetch = commands.add_parser('download')
    fetch.add_argument('tag')
    fetch.add_argument('name')
    args = parser.parse_args()
    try:
        if args.operation == 'install':
            install(args.package, args.bundle)
        elif args.operation == 'repair':
            repair()
        elif args.operation == 'rollback':
            rollback()
        elif args.operation == 'graphics-once':
            set_boot_entry_once('accelerated')
        elif args.operation == 'rollback-once':
            if not rollback_candidate():
                raise ValueError('There is no One OS package update to undo')
            set_boot_entry_once('oneos-rollback')
        elif args.operation == 'repair-boot-menu':
            repair_boot_menu()
        elif args.operation == 'check':
            print(json.dumps(releases(args.channel)))
        else:
            print(json.dumps([str(path) for path in download(args.tag, args.name)]))
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
