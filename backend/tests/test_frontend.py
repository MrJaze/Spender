from app import frontend


def test_serves_the_built_frontend_without_login(client, tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>Spender</title>")
    (tmp_path / "assets" / "index-abc.js").write_text("js")
    (tmp_path / "secret").write_text("secret")
    monkeypatch.setattr(frontend, "DIST", tmp_path)

    assert b"Spender" in client.get("/").data
    assert client.get("/?reset_token=abc").status_code == 200
    assert client.get("/assets/index-abc.js").data == b"js"
    assert client.get("/assets/../secret").status_code != 200
    assert client.get("/api/expenses").status_code == 401


def test_without_a_build_the_page_is_not_found(client, tmp_path, monkeypatch):
    monkeypatch.setattr(frontend, "DIST", tmp_path / "missing")
    assert client.get("/").status_code == 404
