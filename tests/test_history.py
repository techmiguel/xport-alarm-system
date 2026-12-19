def test_alarm_state_follows_enabled_open_zones(managers):
    _, st = managers
    st.add_alarm_event("ZONE_STATE_CHANGE", zone=2, state=0)
    assert st.current_alarm_state.name == "ACTIVE"
    st.add_alarm_event("ZONE_ENABLE_CHANGE", zone=2, enabled=0)
    assert st.current_alarm_state.name == "NORMAL"  # open but disabled zone does not alarm


def test_history_csv_roundtrip(app, managers):
    sec, st = managers
    sec.current_user = "ana"
    st.add_alarm_event("ALARM_TRIGGERED", zone=5, state=0, enabled=1, description="Alarma zona 5", ip="10.0.0.9")
    st.add_alarm_event("SENSOR_CONN", zone=1, state=0, description="Sensor zona 1 DESCONECTADO")

    reloaded = app.AlarmStateManager(sec)
    events = reloaded.get_recent_events()
    assert [e.event_type for e in events] == ["Alarma", "ConexSensor"]
    first = events[0]
    assert (first.zone, first.state, first.enabled, first.user, first.ip) == (5, 0, 1, "ana", "10.0.0.9")


def test_clear_history_persists(app, managers):
    sec, st = managers
    st.add_alarm_event("IP_RESET", description="x")
    st.clear_history()
    assert st.get_recent_events() == []
    assert app.AlarmStateManager(sec).get_recent_events() == []
