"""Client and privileged installer for authenticated One OS updates."""
import argparse
import datetime
import fcntl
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
    os.replace(output.name, filename)


def require_installed(*, allow_incomplete=False):
    if os.geteuid() != 0 or is_live():
        raise PermissionError('An installed One OS session and administrator authentication are required')
    package = PLASMA_PACKAGE if PLASMA_RELEASE.is_file() else PACKAGES
    if not installed_version() and not (allow_incomplete and Path(f'/var/lib/dpkg/info/{package}.list').is_file()):
        raise ValueError('This installation has no One OS update channel')
    STATE.mkdir(mode=0o755, parents=True, exist_ok=True)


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
            version = run('/usr/bin/dpkg-deb', '-f', package, 'Version', capture=True).stdout.strip()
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
            record(current, version, 'installing', snapshot)
            try:
                # APT validates dependencies, takes the package locks, and refuses removals.
                # Without repositories, APT can stage this local archive without fetching other packages.
                sources = Path(folder) / 'sources.list'
                sources.touch()
                package.chmod(0o644)
                Path(folder).chmod(0o711)  # APT's _apt user may read the authenticated package.
                run('/usr/bin/apt-get', '-y', '--no-remove',
                    '-o', f'Dir::Etc::sourcelist={sources}', '-o', 'Dir::Etc::sourceparts=-',
                    '-o', 'Dir::Cache::pkgcache=', '-o', 'Dir::Cache::srcpkgcache=',
                    '-o', 'Dpkg::Options::=--force-confdef', '-o', 'Dpkg::Options::=--force-confold',
                    '-o', 'DPkg::Lock::Timeout=15', 'install', str(package),
                    stdin=subprocess.DEVNULL)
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
