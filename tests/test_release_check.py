"""Tests for tools/release_check.py, which the release workflow runs before it builds."""

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import cpp3d  # noqa: E402
import release_check  # noqa: E402

CODE = Path(cpp3d.__file__).read_text(encoding="utf-8")
TAG = f"v{cpp3d.VERSION}"


def fork_text():
    """cpp3d.py with the wording that rightly differs in the parent repository."""
    head, _, rest = CODE.split('"""', 2)
    text = head + '"""Build and render studies on Windows.\n"""' + rest
    return "".join('PROG = "something else"\n' if line.startswith("PROG = ") else line
                   for line in text.splitlines(keepends=True))


def check(tmp_path, tag, text):
    fork = tmp_path / "windows.py"
    fork.write_bytes(text.replace("\n", "\r\n").encode())
    return release_check.main([tag, str(fork)])


def test_matching_fork_passes(tmp_path):
    assert check(tmp_path, TAG, fork_text()) == 0


def test_other_tag_fails(tmp_path):
    assert check(tmp_path, "v9.9.9", fork_text()) == 1


@pytest.mark.parametrize("old, new", [("-static", "-shared"), ("8388608", "1")])
def test_other_code_fails(tmp_path, old, new):
    assert check(tmp_path, TAG, fork_text().replace(old, new)) == 1


def test_standalone_wording_in_the_fork_fails(tmp_path):
    assert check(tmp_path, TAG, CODE) == 1
