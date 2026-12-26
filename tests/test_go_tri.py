import subprocess
import sys
from pathlib import Path


def test_list_shows():
    """Checks that the entry point starts, with all of its imports."""
    result = subprocess.run(
        [sys.executable, 'go_tri.py', '--list'],
        cwd=Path(__file__).parent.parent,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert 'Warp' in result.stderr
    assert 'failed to import' not in result.stderr
