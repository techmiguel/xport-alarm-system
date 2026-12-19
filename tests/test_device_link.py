"""AlarmDevice against the simulator over real TCP."""
import time

import pytest

from device_sim import DeviceSim


def wait_for(cond, timeout=8.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def sim():
    s = DeviceSim(port=0)
    yield s
    s.stop()


@pytest.fixture
def dev(app, managers, sim):
    sec, st = managers
    d = app.AlarmDevice("127.0.0.1", sim.port, sec, st)
    yield d
    d.disconnect()


def test_connect_syncs_enabled_zones(dev, sim):
    dev.status["enabled"][4] = 0
    assert dev.connect()[0]
    assert wait_for(lambda: sim.enabled == 0xEF)


def test_zone_open_raises_alarm(dev, sim):
    dev.connect()
    assert wait_for(lambda: sim.client is not None)
    sim.set_zone(5, 0)
    assert wait_for(lambda: dev.status["alarm_active"] == 1)
    assert dev.get_zone_status(5)["in_alarm"]
    dev.command_queue.put("R")
    assert wait_for(lambda: sim.alarm_active == 0 and dev.status["alarm_active"] == 0)


def test_status_and_wiring(dev, sim):
    dev.connect()
    assert wait_for(lambda: sim.client is not None)
    sim.set_connected(1, 0)
    dev.command_queue.put("D 0")
    dev.command_queue.put("S")
    assert wait_for(lambda: dev.status["enabled_mask"] == 0xFE and dev.status["connected"][1] == 0)


def test_reconnects_after_link_drop(dev, sim):
    dev.connect()
    assert wait_for(lambda: sim.client is not None)
    sim.close_client()
    assert wait_for(lambda: not dev.connected, timeout=3)
    assert wait_for(lambda: dev.connected and sim.client is not None)  # check loop runs every 2 s
    sim.set_zone(0, 0)
    assert wait_for(lambda: dev.status["zones"][0] == 0)
    types = [e.event_type for e in dev.alarm_state_mgr.get_recent_events()]
    assert "Conexión" in types and "Reconexión" in types
