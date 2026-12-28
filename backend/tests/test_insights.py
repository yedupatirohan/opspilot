from tests.test_incidents import client  # noqa: F401  (shared fixture)


def add(client, title, description):
    client.post("/api/incidents", json={"title": title, "description": description})


def test_overview_and_similar(client) -> None:  # noqa: F811
    add(client, "API 500", "database connection failures")
    add(client, "Login broken", "database connection failures on login")
    add(client, "Disk alert", "storage volume is full")
    assert client.get("/api/analytics/overview").json()["total"] == 3
    assert [m["id"] for m in client.get("/api/incidents/1/similar").json()] == [2]
    assert client.get("/api/incidents/9/similar").status_code == 404
