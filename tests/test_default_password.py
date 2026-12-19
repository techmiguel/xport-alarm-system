import pytest


@pytest.fixture
def admin(app, managers):
    sec, st = managers
    sec.register_user(app.DEFAULT_ADMIN_USER, app.DEFAULT_ADMIN_PASSWORD, "admin")
    sec.authenticate(app.DEFAULT_ADMIN_USER, app.DEFAULT_ADMIN_PASSWORD)
    return sec, st


def test_default_password_is_detected(app, admin):
    sec, _ = admin
    assert sec.has_default_password("admin")
    sec.register_user("ana", "another-pass")
    assert not sec.has_default_password("ana")
    assert not sec.has_default_password("nobody")


@pytest.mark.parametrize("new,confirm,reason", [
    ("short7!", "short7!", "al menos 8"),
    ("admin123", "admin123", "fábrica"),
    ("long-enough-1", "long-enough-2", "no coinciden"),
])
def test_bad_new_password_rejected(app, admin, new, confirm, reason):
    sec, st = admin
    ok, message = app.change_default_password(sec, st, new, confirm)
    assert not ok and reason in message
    assert sec.has_default_password("admin")
    assert st.get_recent_events() == []


def test_change_applies_and_is_logged(app, admin):
    sec, st = admin
    ok, _ = app.change_default_password(sec, st, "n3w-strong-pass", "n3w-strong-pass")
    assert ok
    assert not sec.has_default_password("admin")
    assert not sec.authenticate("admin", "admin123")[0]
    assert sec.authenticate("admin", "n3w-strong-pass")[0]
    last = st.get_recent_events()[-1]
    assert last.event_type == "Contraseña" and last.user == "admin"


def test_only_admins_can_create_admins(app, managers):
    sec, _ = managers
    assert sec.allowed_roles() == ["operator"]  # login screen: nobody signed in
    sec.register_user("root", "root-pass-123", "admin")
    sec.authenticate("root", "root-pass-123")
    assert sec.allowed_roles() == ["operator", "admin"]
