"""Run unprivileged with python3 -B tests/test_voice_control.py; never invoke systemd."""
import hashlib
import importlib.util
import io
import os
import tarfile
from unittest.mock import patch
from pathlib import Path
import tempfile

spec = importlib.util.spec_from_file_location('control', Path(__file__).parents[1] / 'bin/voice-control.py')
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)
with tempfile.TemporaryDirectory() as directory:
    base = Path(directory).resolve()
    control.BASE = base
    control.PREFIX = base / 'manual'
    control.UNIT = base / 'unit.service'
    control.INI = base / 'agent.ini'
    control.system = lambda *args: (_ for _ in ()).throw(AssertionError('unexpected systemd call'))
    (base / 'unit').write_text('managed')
    assert control.managed()
    control.PREFIX.mkdir()
    (control.PREFIX / 'customer').write_text('keep')
    assert not control.managed()
    try:
        control.control('remove')
    except ValueError:
        pass
    else:
        raise AssertionError('unmanaged prefix accepted')
    assert (control.PREFIX / 'customer').read_text() == 'keep'
    control.PREFIX = base / 'link'
    control.PREFIX.symlink_to(base / 'manual')
    assert not control.managed()

    control.PREFIX = base / 'runtime'
    control.target = lambda: 'fixture'
    control.__file__ = str(base / 'bin/voice-control.py')
    Path(control.__file__).parent.mkdir()
    Path(control.__file__).write_text('fixture')
    archive = base / 'assets/voice-runtime/fixture.tar.gz'
    archive.parent.mkdir(parents=True)
    (base / 'systemd').mkdir()
    (base / 'systemd/unit.service').write_text('managed')
    control.UNIT.write_text('managed')
    control.INI.write_text('fixture')
    control.INI.chmod(0o640)
    wants = base / 'multi-user.target.wants/unit.service'
    wants.parent.mkdir()
    calls = []
    control.system = lambda *args: calls.append(args)

    def release(content):
        with tarfile.open(archive, 'w:gz') as tar:
            for path in ('bin/voice-tunnel', 'sbin/asterisk', 'documentation/core-en_US.xml'):
                info = tarfile.TarInfo(path)
                info.size = len(content)
                tar.addfile(info, io.BytesIO(content))
        Path(str(archive) + '.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest())

    original_stat = Path.stat

    def root_stat(path, *args, **kwargs):
        result = original_stat(path, *args, **kwargs)
        return os.stat_result((*result[:4], 0, *result[5:]))

    with patch.object(Path, 'stat', root_stat), patch.object(control, 'MANUAL', base / 'absent'):
        release(b'old')
        control.stage()
        assert not control.PREFIX.exists()
        control.install()
        release(b'new')
        control.stage()
        assert not calls and (control.PREFIX / 'bin/voice-tunnel').read_bytes() == b'new'
        assert next(base.glob('.sedasanj-voice-backup-*/runtime/bin/voice-tunnel')).read_bytes() == b'old'
        assert (base / 'installed').read_bytes() == (base / 'digest').read_bytes()
        wants.symlink_to(control.UNIT)
        control.stage()
        assert calls == [('restart', 'unit.service')]
        (control.PREFIX / 'customer').write_text('keep')
        release(b'unsafe')
        try:
            control.stage()
        except ValueError:
            pass
        else:
            raise AssertionError('modified runtime accepted')
        assert (control.PREFIX / 'customer').read_text() == 'keep'
        # Disabling must still work after an upgrade when BASE/unit is missing.
        calls.clear()
        (control.BASE / 'unit').unlink()
        control.control('stop')
        assert calls == [('stop', 'unit.service'), ('disable', 'unit.service')]
        (control.BASE / 'unit').write_text('managed')
        control.UNIT.unlink()
        control.UNIT.symlink_to(control.BASE / 'unit')
        try:
            control.control('stop')
        except ValueError:
            pass
        else:
            raise AssertionError('symlinked unit accepted')
