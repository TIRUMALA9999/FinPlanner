from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_agent_endpoint_requires_authentication():
    response = client.post(
        "/api/agent/chat",
        json={"prompt": "What is my balance?"},
    )

    assert response.status_code == 401


def test_agent_endpoint_returns_structured_response(auth_headers):
    fake_result = {
        "response": "Your total balance is 1000.",
        "tools_used": ["get_balance"],
        "steps": 2,
        "stopped_reason": "final_answer",
    }

    with patch(
        "app.api.v1.endpoints.agent.run_agent",
        return_value=fake_result,
    ) as mock_run_agent:
        response = client.post(
            "/api/agent/chat",
            json={"prompt": "What is my balance?"},
            headers=auth_headers,
        )

    assert response.status_code == 200
    assert response.json() == fake_result
    mock_run_agent.assert_called_once_with(
        "What is my balance?"
    )