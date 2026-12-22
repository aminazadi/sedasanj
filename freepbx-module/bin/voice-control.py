#!/usr/bin/python3 -I
"""Fixed operations only. Stage trusted release assets during root activation, never from GUI input."""
import fcntl
import hashlib
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile

BASE = Path('/etc/sedasanj-voice')
PREFIX = Path('/opt/sedasanj-voice')
UNIT = Path('/etc/systemd/system/sedasanj-voice-agent.service')
INI = BASE / 'agent.ini'
MARK = '.sedasanj-managed'


def require(condition):
    if not condition:
        raise ValueError()


def system(*args):
    subprocess.run(['/bin/systemctl', *args], check=True, timeout=45, stdin=subprocess.DEVNULL)


def atomic(path, data, mode=0o644):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
    if mode == 0o640:
        shutil.chown(stream.name, group='asterisk')
    os.chmod(stream.name, mode)
    os.replace(stream.name, path)


def target():
    release = Path('/etc/os-release').read_text()
    name = '-'.join(re.search(r'^' + key + r'="?([a-z0-9.]+)"?$', release, re.M)[1]
                    for key in ('ID', 'VERSION_ID'))
    arch = platform.machine()
    require(arch in ('x86_64', 'aarch64'))
    return name + '-' + arch


def managed():
    if PREFIX.is_symlink():
        return False
    if not PREFIX.exists():
        return True
    marker = PREFIX / MARK
    return (PREFIX.stat().st_uid == 0 and not PREFIX.stat().st_mode & 0o022
            and not marker.is_symlink() and marker.is_file() and marker.stat().st_uid == 0
            and marker.read_bytes() == (BASE / 'installed').read_bytes())


def stage():
    module = Path(__file__).resolve().parents[1]
    archive = module / 'assets/voice-runtime' / (target() + '.tar.gz')
    data = archive.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    require(digest == Path(str(archive) + '.sha256').read_text().split()[0])
    unit = (module / 'systemd' / UNIT.name).read_bytes()
    require(not UNIT.is_symlink() and (not UNIT.exists() or
            ((BASE / 'unit').is_file() and UNIT.read_bytes() == (BASE / 'unit').read_bytes() == unit)))
    require(managed())
    atomic(BASE / 'runtime.tar.gz', data, 0o600)
    atomic(BASE / 'digest', digest.encode())
    atomic(BASE / 'target', target().encode())
    atomic(BASE / 'unit', unit)
    atomic(BASE / 'control', Path(__file__).read_bytes(), 0o755)


def install():
    require((BASE / 'target').read_text() == target())
    archive = BASE / 'runtime.tar.gz'
    digest = (BASE / 'digest').read_text()
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == digest)
    require(not PREFIX.exists() and not PREFIX.is_symlink())
    PREFIX.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=PREFIX.parent) as tmp:
        root = Path(tmp) / 'runtime'
        root.mkdir(mode=0o755)
        with tarfile.open(archive, 'r:gz') as tar:
            for item in tar:
                if item.isdir():
                    continue
                require(item.isfile() and re.fullmatch(
                    r'bin/voice-tunnel|sbin/asterisk|documentation/core-en_US\.xml'
                    r'|lib/libasterisk[a-z0-9_]*\.so\.[0-9.]+|lib/asterisk/modules/[a-z0-9_]+\.so', item.name))
                dest = root / item.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('xb') as out:
                    shutil.copyfileobj(tar.extractfile(item), out)
                dest.chmod(0o755)
        require((root / 'sbin/asterisk').is_file() and (root / 'bin/voice-tunnel').is_file())
        (root / MARK).write_text(digest)
        atomic(BASE / 'installed', digest.encode())
        atomic(BASE / 'manifest', '\n'.join(sorted(str(p.relative_to(root)) for p in root.rglob('*'))).encode())
        root.rename(PREFIX)


def control(action):
    unit = (BASE / 'unit').read_bytes()
    require(not UNIT.is_symlink() and (not UNIT.exists() or UNIT.read_bytes() == unit))
    require(managed())
    if action == 'prepare':
        driver, port = sys.stdin.readline(32).strip().split()
        require(driver in ('chan_sip', 'pjsip') and re.fullmatch('[1-9][0-9]{0,4}', port)
                and int(port) <= 65535 and port not in ('15060', '15062', '15063'))
        require(not INI.exists() and not Path('/etc/asterisk-recording-uploader/voice-agent.ini').exists())
        if not PREFIX.exists():
            install()
        require((PREFIX / MARK).read_bytes() == (BASE / 'digest').read_bytes())
        atomic(UNIT, unit)
        system('daemon-reload')
        atomic(INI, f'driver={driver}\npbx_port={port}\nlocal_secret={secrets.token_hex(32)}\n'.encode(), 0o640)
    elif action == 'start':
        require(INI.is_file() and UNIT.is_file() and (PREFIX / MARK).is_file())
        system('enable', '--now', UNIT.name)
    elif action in ('stop', 'remove'):
        if UNIT.exists():
            system('disable', '--now', UNIT.name)
        if action == 'remove':
            if PREFIX.exists():
                paths = list(PREFIX.rglob('*'))
                require(not any(p.is_symlink() or os.path.ismount(p) for p in paths))
                require(sorted(str(p.relative_to(PREFIX)) for p in paths) == (BASE / 'manifest').read_text().splitlines())
            if UNIT.exists():
                UNIT.unlink()
                system('daemon-reload')
            if PREFIX.exists():
                require(shutil.rmtree.avoids_symlink_attacks and not os.path.ismount(PREFIX))
                shutil.rmtree(PREFIX)
            if INI.exists():
                INI.unlink()
    else:
        raise ValueError()


def main():
    require(os.geteuid() == 0 and len(sys.argv) == 2)
    os.environ.clear()
    os.environ['PATH'] = '/usr/sbin:/usr/bin:/sbin:/bin'
    os.umask(0o022)
    BASE.mkdir(mode=0o755, exist_ok=True)
    require(not BASE.is_symlink() and BASE.stat().st_uid == 0 and not BASE.stat().st_mode & 0o022)
    with (BASE / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if sys.argv[1] == 'stage':
            stage()
        else:
            control(sys.argv[1])


if __name__ == '__main__':
    try:
        main()
    except Exception:
        sys.exit('SS-VOICE-0007 Check the signed runtime, ownership, systemd and host compatibility.')
