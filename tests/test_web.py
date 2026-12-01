from starlette.testclient import TestClient

from server.web import build_web_app

REQUEST = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
HEADERS = {"accept": "application/json, text/event-stream"}


def test_server_answers_behind_a_gateway_host_name():
    with TestClient(build_web_app(), base_url="https://abc.example") as client:
        response = client.post("/mcp", json=REQUEST, headers=HEADERS)
    assert response.status_code == 200
    assert "create_post" in response.text
