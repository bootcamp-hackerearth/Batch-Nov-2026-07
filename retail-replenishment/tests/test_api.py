def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json["status"] == "success"


def test_reject_without_reason(client):
    response = client.post("/api/v1/recommendations/1/decision", json={
        "approver": "manager",
        "decision": "rejected",
    })
    assert response.status_code == 404
