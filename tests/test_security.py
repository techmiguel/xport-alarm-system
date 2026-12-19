def test_register_and_authenticate(managers):
    sec, _ = managers
    assert sec.register_user("ana", "s3cret-pass", "operator")[0]
    assert sec.authenticate("ana", "s3cret-pass")[0]
    assert sec.current_user == "ana"
    assert not sec.is_admin()


def test_wrong_password_and_unknown_user(managers):
    sec, _ = managers
    sec.register_user("ana", "s3cret-pass")
    assert sec.authenticate("ana", "wrong") == (False, "Contraseña incorrecta")
    assert sec.authenticate("bob", "x") == (False, "Usuario no encontrado")
    assert sec.current_user is None


def test_duplicate_user_rejected(managers):
    sec, _ = managers
    sec.register_user("ana", "a")
    assert sec.register_user("ana", "b") == (False, "Usuario ya existe")


def test_admin_role(managers):
    sec, _ = managers
    sec.register_user("root", "admin-pass", "admin")
    sec.authenticate("root", "admin-pass")
    assert sec.is_admin()


def test_users_file_has_no_plain_password(app, managers):
    sec, _ = managers
    sec.register_user("ana", "s3cret-pass")
    raw = open(app.USERS_FILE, "rb").read()
    assert b"s3cret-pass" not in raw and b"ana" not in raw  # hashed, and encrypted at rest
    assert app.SecurityManager()._load_users()["ana"]["role"] == "operator"  # same key reloads it
