"""Where laserlock keeps its settings and logs, from a checkout and from an installed wheel.

HeLab issue #13: an installed laserlock wrote config.local.json and logs/ into site-packages (the package's
parent), shared with any other app doing the same: PiLabCam's labcam did, and laserlock's save_local then
erased labcam's saved regions. Needs no instruments and no Qt.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytest.importorskip("laserlock")

from laserlock import config  # noqa: E402

# Run in a fresh interpreter from `cwd`, `site` (an unpacked install) first on its path: prints laserlock's
# folders as JSON. laserlock.config needs numpy (via controller), which the test environment has.
PROBE = """
import json, sys
sys.path.insert(0, sys.argv[1])
from laserlock import config
print(json.dumps({"package": str(config.PACKAGE), "home": str(config.HOME), "user": str(config.user_folder())}))
"""


def probe(site: Path, cwd: Path, **env: str) -> dict:
    environment = {k: v for k, v in os.environ.items() if k != "LASERLOCK_HOME"}
    environment.update(env)
    out = subprocess.run([sys.executable, "-c", PROBE, str(site)], cwd=cwd, env=environment,
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def unpack_wheel(tmp_path: Path) -> Path:
    """Builds laserlock's wheel and unpacks it as an installer would (a wheel is a zip of site-packages' files)."""
    if importlib.util.find_spec("setuptools") is None:
        pytest.skip("setuptools isn't installed (CI installs it)")
    dist = tmp_path / "dist"
    subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation", "-q", "-w", str(dist),
                    str(ROOT)], check=True)
    (wheel,) = dist.glob("laserlock-*.whl")
    site = tmp_path / "site-packages"
    with zipfile.ZipFile(wheel) as z:
        z.extractall(site)
    return site


def test_a_checkout_keeps_its_files_beside_the_readme() -> None:
    if os.environ.get("LASERLOCK_HOME"):
        pytest.skip("LASERLOCK_HOME is set")
    if config.PACKAGE.parent != ROOT:
        pytest.skip("laserlock is imported from an install, not this checkout")
    assert config.HOME == ROOT


def test_an_installed_wheel_uses_its_own_user_folder(tmp_path: Path) -> None:
    site = unpack_wheel(tmp_path)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    data = tmp_path / "xdg"
    found = probe(site, outside, XDG_DATA_HOME=str(data), LOCALAPPDATA=str(data))
    assert Path(found["package"]) == site / "laserlock"
    assert found["home"] == found["user"]
    assert Path(found["home"]).name == "WavemeterLaserLock"
    assert site not in Path(found["home"]).parents and Path(found["home"]) != site


def test_laserlock_home_names_another_folder(tmp_path: Path) -> None:
    site = unpack_wheel(tmp_path)
    mine = tmp_path / "mine"
    assert Path(probe(site, tmp_path, LASERLOCK_HOME=str(mine))["home"]) == mine.resolve()


def test_save_local_creates_the_folder(tmp_path: Path) -> None:
    home = tmp_path / "new" / "WavemeterLaserLock"
    cfg = config.load(home)
    cfg["lock"]["kp"] = 0.5
    config.save_local(cfg, home)
    assert config.load(home)["lock"]["kp"] == 0.5


def test_user_folder_is_per_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert config.user_folder().name == "WavemeterLaserLock"
    assert config.user_folder("PiLabCam") != config.user_folder()
