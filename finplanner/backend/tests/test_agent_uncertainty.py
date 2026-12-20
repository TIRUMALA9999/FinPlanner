from app.agents.uncertainty import add_uncertainty, detect_uncertainty


def test_confident_final_answer_has_no_uncertainty():
    result = {
        "response": "Your balance is 1000.",
        "tools_used": ["get_balance"],
        "artifacts": [],
        "steps": 2,
        "stopped_reason": "final_answer",
    }

    assert detect_uncertainty(result) is None
    assert add_uncertainty(result)["uncertainty"] is None


def test_partial_result_has_medium_uncertainty():
    result = {
        "response": "This total may be incomplete.",
        "tools_used": ["get_spending"],
        "artifacts": [],
        "steps": 2,
        "stopped_reason": "final_answer",
    }

    uncertainty = detect_uncertainty(result)

    assert uncertainty["level"] == "medium"


def test_unverified_result_has_medium_uncertainty():
    result = {
        "response": "I could not verify that from the documents.",
        "tools_used": ["search_documents"],
        "artifacts": [],
        "steps": 2,
        "stopped_reason": "final_answer",
    }

    uncertainty = detect_uncertainty(result)

    assert uncertainty["level"] == "medium"


def test_stopped_agent_has_low_uncertainty():
    result = {
        "response": "I could not finish checking.",
        "tools_used": [],
        "artifacts": [],
        "steps": 5,
        "stopped_reason": "max_steps",
    }

    uncertainty = detect_uncertainty(result)

    assert uncertainty["level"] == "low"