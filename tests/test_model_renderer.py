import shutil
import subprocess
from pathlib import Path
import pytest
from bridge.model_renderer import RENDERER_JS


def test_mobile_gestures_coalesce_and_restore_render_quality(tmp_path):
    node=shutil.which('node')
    if not node:pytest.skip('Node required for mocked WebGL gesture test; browser verification covers NAS output.')
    source=tmp_path/'renderer.js';source.write_text(RENDERER_JS)
    subprocess.run([node,str(Path(__file__).parent/'fixtures/renderer_gestures.cjs'),str(source)],check=True,capture_output=True,text=True)
