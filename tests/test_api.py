import pytest
from fastapi.testclient import TestClient

from src import database
from src.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    database.init_db()
    yield


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "broken"
    assert "version" in body


def test_create_todo():
    response = client.post("/todos", json={"title": "Buy milk", "description": "2L"})
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Buy milk"
    assert body["description"] == "2L"
    assert body["completed"] is False
    assert body["id"] >= 1


def test_create_todo_validation_error():
    response = client.post("/todos", json={})
    assert response.status_code == 422


def test_list_todos_empty():
    response = client.get("/todos")
    assert response.status_code == 200
    assert response.json() == []


def test_list_and_filter_by_completed():
    client.post("/todos", json={"title": "A"})
    created = client.post("/todos", json={"title": "B"}).json()
    client.put(
        f"/todos/{created['id']}",
        json={"title": "B"},
        params={"completed": True},
    )
    active = client.get("/todos", params={"completed": False}).json()
    done = client.get("/todos", params={"completed": True}).json()
    assert [t["title"] for t in active] == ["A"]
    assert [t["title"] for t in done] == ["B"]


def test_get_todo_not_found():
    response = client.get("/todos/9999")
    assert response.status_code == 404


def test_update_todo():
    todo = client.post("/todos", json={"title": "Old"}).json()
    response = client.put(
        f"/todos/{todo['id']}",
        json={"title": "New", "description": "d"},
        params={"completed": True},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New"
    assert body["completed"] is True


def test_update_todo_not_found():
    response = client.put("/todos/9999", json={"title": "X"})
    assert response.status_code == 404


def test_delete_todo():
    todo = client.post("/todos", json={"title": "To delete"}).json()
    response = client.delete(f"/todos/{todo['id']}")
    assert response.status_code == 200
    assert client.get(f"/todos/{todo['id']}").status_code == 404


def test_delete_todo_not_found():
    response = client.delete("/todos/9999")
    assert response.status_code == 404


def test_stats():
    """Тест endpoint /stats."""
    client.post("/todos", json={"title": "Test task"})
    response = client.get("/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "completed" in data
    assert "active" in data
    assert data["total"] >= 1
