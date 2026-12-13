import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
            "APP_URL": "http://app.test",
            "SMTP_HOST": "",
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def register(app):
    """Register a user and return a client logged in as them."""

    def _register(username="anna", email="anna@example.com", password="password1"):
        client = app.test_client()
        response = client.post(
            "/api/auth/register",
            json={
                "username": username,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
        )
        assert response.status_code == 201, response.json
        return client

    return _register
