"""Settings: `config.json` in laserlock's folder overrides the defaults below; `config.local.json` (not in Git)
is what the window last used. Lock limits are always kept inside the DG1022's hard 0-7 V.

`HOME`, laserlock's folder, holds those two files and `logs/`. From a checkout (the README's editable install)
it is the checkout itself, beside the README, as before; from an installed wheel it is this user's own
WavemeterLaserLock folder, never site-packages (a read-only install couldn't save there, and other apps
installed beside laserlock would share the folder; HeLab issue #13). `LASERLOCK_HOME` names another folder.
"""

from __future__ import annotations

import copy
import json
import os
import sys
import tomllib
from pathlib import Path
from typing import Any

from .controller import LockSettings
from .devices import HARD_V_MAX, HARD_V_MIN

PACKAGE = Path(__file__).resolve().parent
APP = "WavemeterLaserLock"  # the per-user folder's name


def _is_checkout(folder: Path) -> bool:
    """Whether `folder` is laserlock's own source checkout: its pyproject.toml names the laserlock project."""
    try:
        with (folder / "pyproject.toml").open("rb") as f:
            return tomllib.load(f).get("project", {}).get("name") == "laserlock"
    except (OSError, tomllib.TOMLDecodeError):
        return False


def user_folder(app: str = APP) -> Path:
    """This user's folder for `app`'s settings and logs, where each system keeps an app's own files."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(Path.home(), "AppData", "Local")
        return Path(base) / app
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / app
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / app


def find_home() -> Path:
    """`LASERLOCK_HOME`, else the checkout laserlock runs from, else this user's WavemeterLaserLock folder."""
    named = os.environ.get("LASERLOCK_HOME")
    if named:
        return Path(named).expanduser().resolve()
    if _is_checkout(PACKAGE.parent):
        return PACKAGE.parent
    return user_folder()


HOME = find_home()
DEFAULTS: dict[str, Any] = {
    "wavemeter": {"dll": r"C:\Windows\System32\wlmData.dll", "channel": 1, "close_server_on_exit": True},
    "dg1022": {"resource": "auto", "channel": 1, "min_interval_s": 0.1},
    "lock": {"setpoint_thz": 276.767676767677, "kp": 0.0, "ki": 0.0, "sign": 1, "v_min": 0.0, "v_max": 7.0,
             "max_step": 0.01, "capture_mhz": 1000.0},
    "calibration": {"step_v": 0.05, "settle_s": 1.0, "average_s": 1.0},
    "sweep": {"v_start": 0.0, "v_stop": 7.0, "step": 0.05, "settle_s": 0.1, "dwell_s": 0.2},
    # saved setpoints: {"thz": f} or {"nm": vacuum wavelength}, optional "name"; the window can add and remove
    "presets": [{"thz": 276.767676767677}, {"nm": 1083.33064456}],
    "ui": {"show_plots": True, "show_sweep": True},
    # a mode hop: a jump of at least min_jump_mhz that holds for `confirm` readings in a row and min_hold_s
    "hops": {"min_jump_mhz": 1000.0, "confirm": 3, "min_hold_s": 0.2},
}


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v  # lists replace
    return out


def load(home: Path = HOME) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULTS)
    for name in ("config.json", "config.local.json"):
        path = home / name
        if path.is_file():
            cfg = _merge(cfg, json.loads(path.read_text(encoding="utf-8")))
    return cfg


def save_local(cfg: dict[str, Any], home: Path = HOME) -> None:
    keep = {k: cfg[k] for k in ("lock", "calibration", "sweep", "presets", "ui", "hops") if k in cfg}
    home.mkdir(parents=True, exist_ok=True)
    (home / "config.local.json").write_text(json.dumps(keep, indent=2), encoding="utf-8")


def lock_settings(cfg: dict[str, Any]) -> LockSettings:
    s = LockSettings(**{k: v for k, v in cfg["lock"].items() if k in LockSettings.__dataclass_fields__})
    return clamp(s)


def clamp(s: LockSettings) -> LockSettings:
    s.v_min = min(max(s.v_min, HARD_V_MIN), HARD_V_MAX)
    s.v_max = min(max(s.v_max, s.v_min), HARD_V_MAX)
    s.sign = 1 if s.sign >= 0 else -1
    return s
