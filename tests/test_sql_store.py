"""Runs the same API checks against the database store, using in-memory SQLite (no PostgreSQL needed)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import items as items_router
from app.schemas import ItemCreate
from app.sql_store import SqlItemStore, normalize_url

client = TestClient(app)


@pytest.fixture
def sql_store(monkeypatch):
    s = SqlItemStore("sqlite://")
    monkeypatch.setattr(items_router, "store", s)
    yield s
    s.clear()


def test_normalize_url():
    assert normalize_url("postgresql://u:p@localhost:5432/db") == "postgresql+psycopg://u:p@localhost:5432/db"
    assert normalize_url("postgres://u:p@localhost/db") == "postgresql+psycopg://u:p@localhost/db"
    assert normalize_url("sqlite://") == "sqlite://"


def test_crud_flow_with_database(sql_store):
    r = client.post("/items", json={"name": "Book", "price": 12.5})
    assert r.status_code == 201
    item = r.json()
    assert item == {"id": 1, "name": "Book", "description": None, "price": 12.5, "in_stock": True}

    assert client.get("/items").json() == [item]
    assert client.get("/items/1").json() == item

    r = client.patch("/items/1", json={"price": 10, "in_stock": False})
    assert r.status_code == 200
    assert r.json()["price"] == 10
    assert r.json()["in_stock"] is False
    assert r.json()["name"] == "Book"

    assert client.delete("/items/1").status_code == 204
    assert client.get("/items/1").status_code == 404


def test_not_found_with_database(sql_store):
    assert client.get("/items/99").status_code == 404
    assert client.patch("/items/99", json={"price": 1}).status_code == 404
    assert client.delete("/items/99").status_code == 404


def test_data_survives_a_new_store_object(tmp_path):
    """A new store on the same database sees old data, like the app after a restart."""
    url = f"sqlite:///{tmp_path / 'test.db'}"
    first = SqlItemStore(url)
    first.create(ItemCreate(name="Pen", price=1.5))
    second = SqlItemStore(url)
    assert [i.name for i in second.list()] == ["Pen"]
