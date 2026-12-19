import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "SistemaAlarma8Zonas_PC"), str(ROOT / "tools")]

# The app creates config/ and logs/ in the working directory on import: keep them out of the repo
_cwd = os.getcwd()
os.chdir(tempfile.mkdtemp())
import alarm_system  # noqa: E402
os.chdir(_cwd)


@pytest.fixture
def app(tmp_path, monkeypatch):
    """alarm_system with every data file redirected to a fresh temp folder."""
    for name, filename in [("USERS_FILE", "users.json"), ("ALARM_HISTORY_FILE", "alarm_history.csv"),
                           ("ALARM_STATE_FILE", "alarm_state.json"), ("LOG_FILE", "alarm_system.log"),
                           ("ZONE_NAMES_FILE", "zone_names.json"), ("DEVICE_NAMES_FILE", "device_names.json")]:
        monkeypatch.setattr(alarm_system, name, str(tmp_path / filename))
    monkeypatch.setattr(alarm_system, "CONFIG_DIR", str(tmp_path))
    return alarm_system


@pytest.fixture
def managers(app):
    sec = app.SecurityManager()
    return sec, app.AlarmStateManager(sec)
