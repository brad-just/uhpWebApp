import pytest

from uhp_app import create_app
from uhp_app.models import db


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "SESSION_COOKIE_SECURE": False,
        }
    )
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(client):
    def _make(email="a@example.edu", password="correct-horse", name="Ann"):
        return client.post(
            "/register",
            data={"email": email, "name": name, "password": password},
            follow_redirects=False,
        )

    return _make
