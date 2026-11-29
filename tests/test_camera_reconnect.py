import shutil
import subprocess
from pathlib import Path
import pytest


def test_camera_bounded_reconnect_and_stop():
    if not shutil.which('node'):pytest.skip('Node unavailable')
    result=subprocess.run(['node','tests/fixtures/camera_reconnect.cjs'],cwd=Path(__file__).parents[1],capture_output=True,text=True,timeout=10)
    assert result.returncode==0,result.stdout+result.stderr

# This assertion is included in the same source suite below; no device process is started.
