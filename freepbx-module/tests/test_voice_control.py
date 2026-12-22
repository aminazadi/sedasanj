"""Run unprivileged with python3 -B tests/test_voice_control.py; never invoke systemd."""
import importlib.util
from pathlib import Path
import tempfile

spec = importlib.util.spec_from_file_location('control', Path(__file__).parents[1] / 'bin/voice-control.py')
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)
with tempfile.TemporaryDirectory() as directory:
    base = Path(directory)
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
