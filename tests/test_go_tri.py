import subprocess
import sys
from pathlib import Path

import pytest

from go_tri import MAX_FPS


def run_go_tri(*args):
    return subprocess.run(
        [sys.executable, 'go_tri.py', *args],
        cwd=Path(__file__).parent.parent,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_list_shows():
    """Checks that the entry point starts, with all of its imports."""
    result = run_go_tri('--list')
    assert result.returncode == 0, result.stderr
    assert 'Warp' in result.stderr
    assert 'failed to import' not in result.stderr


@pytest.mark.parametrize('fps', [0, -1, MAX_FPS + 1, 'fast'])
def test_rejects_bad_frame_rate(fps):
    result = run_go_tri(f'--fps={fps}', '--list')
    assert result.returncode != 0
    assert 'argument --fps' in result.stderr


def test_accepts_highest_frame_rate():
    result = run_go_tri(f'--fps={MAX_FPS}', '--list')
    assert result.returncode == 0, result.stderr
