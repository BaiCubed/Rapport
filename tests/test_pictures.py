"""The pictures of the README show the current records."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("fontTools")
ASSETS = Path(__file__).parents[1] / "assets"
sys.path.insert(0, str(ASSETS / "src"))

import draw  # noqa: E402
import kit  # noqa: E402


@pytest.mark.parametrize("name", draw.PICTURES)
def test_pictures_are_up_to_date(name, tmp_path, monkeypatch):
    monkeypatch.setattr(kit, "OUT", tmp_path)
    for theme in ("light", "dark", "auto"):
        draw.PICTURES[name](theme)
    drawn = sorted(tmp_path.iterdir())
    assert len(drawn) == 3
    for path in drawn:
        same = path.read_text(encoding="utf-8") == (ASSETS / path.name).read_text(encoding="utf-8")
        assert same, f"{path.name} is old, run: python assets/src/draw.py {name}"
