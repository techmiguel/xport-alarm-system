import pytest

from device_sim import DeviceSim


@pytest.fixture
def dev(app, managers):
    sec, st = managers
    return app.AlarmDevice("127.0.0.1", 0, sec, st)


def test_status_line(dev):
    dev._process_received_line("S 251 E:127 A:1 K:239")
    s = dev.status
    assert s["zones"] == [1, 1, 0, 1, 1, 1, 1, 1]
    assert s["enabled"] == [1] * 7 + [0]
    assert s["alarm_active"] == 1
    assert s["connected"] == [1, 1, 1, 1, 0, 1, 1, 1]
    assert dev.alarm_state_mgr.current_alarm_state.name == "ACTIVE"


def test_status_line_without_connectivity_field(dev):
    dev._process_received_line("S 255 E:255 A:0")  # firmware before v3 had no K field
    assert dev.status["zones"] == [1] * 8 and dev.status["connected"] == [1] * 8


def test_zone_and_alarm_events(dev):
    dev._process_received_line("Z3:0")
    dev._process_received_line("!Z3")
    assert dev.get_zone_status(3) == {"state": 0, "enabled": 1, "connected": 1, "in_alarm": True}
    assert dev.status["alarm_active"] == 1
    types = [e.event_type for e in dev.alarm_state_mgr.get_recent_events()]
    assert types == ["Estado", "Alarma"]


def test_reset_clears_alarm(dev):
    dev._process_received_line("!Z1")
    dev._process_received_line("R OK")
    assert dev.status["alarm_active"] == 0


def test_enable_disable_updates_mask(dev):
    dev._process_received_line("D Z6")
    assert dev.status["enabled"][6] == 0 and dev.status["enabled_mask"] == 0xBF
    dev._process_received_line("E Z6")
    assert dev.status["enabled_mask"] == 0xFF


def test_sensor_wiring_event(dev):
    dev._process_received_line("C2:0")
    assert dev.get_zone_status(2)["connected"] == 0
    assert dev.alarm_state_mgr.get_recent_events()[-1].event_type == "ConexSensor"


def test_ip_reset_reaches_ui_queue(dev):
    dev._process_received_line("IP_RST")
    queued = [dev.receive_queue.get_nowait() for _ in range(dev.receive_queue.qsize())]
    assert "__IP_RST__" in queued and "IP_RST" in queued


@pytest.mark.parametrize("line", ["Zx:1", "Z9:0", "!Zq", "C", "?ERR", "garbage"])
def test_malformed_lines_do_not_crash(dev, line):
    dev._process_received_line(line)
    assert dev.status["zones"] == [1] * 8


@pytest.mark.parametrize("cmd,reply", [
    ("S", "S 255 E:255 A:0 K:255\r\n"), ("R", "R OK\r\n"), ("E 3", "E Z3\r\n"),
    ("D 7", "D Z7\r\n"), ("D 8", "?ERR\r\n"), ("X", "?ERR\r\n"),
    ("H", "H S=Status R=Reset E n=Enable D n=Disable\r\n"),
])
def test_simulator_replies_like_firmware(cmd, reply):
    sim = DeviceSim(port=0)
    try:
        assert sim.handle(cmd) == reply
    finally:
        sim.stop()
