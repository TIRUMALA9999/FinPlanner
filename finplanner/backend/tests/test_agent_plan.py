from app.agents.plan import build_agent_plan


def test_simple_balance_question_skips_preview():
    plan = build_agent_plan("What is my account balance?")

    assert plan["requires_preview"] is False
    assert plan["risk_level"] == "low"
    assert plan["steps"] == []


def test_multi_intent_question_requires_preview():
    plan = build_agent_plan(
        "How much did I receive from stocks and what is my balance?"
    )

    assert plan["requires_preview"] is True
    assert plan["risk_level"] == "medium"
    assert "Check your account balances." in plan["steps"]
    assert (
        "Analyze matching transactions and calculate totals."
        in plan["steps"]
    )


def test_image_generation_requires_preview():
    plan = build_agent_plan(
        "Generate an image of a green piggy bank."
    )

    assert plan["requires_preview"] is True
    assert plan["risk_level"] == "medium"
    assert "Generate the requested image." in plan["steps"]


def test_write_request_requires_confirmation_preview():
    plan = build_agent_plan("Add transaction of 500 for groceries.")

    assert plan["requires_preview"] is True
    assert plan["risk_level"] == "high"
    assert (
        "Show the exact change for your confirmation before saving."
        in plan["steps"]
    )


def test_delete_request_is_high_risk():
    plan = build_agent_plan("Delete my latest transaction.")

    assert plan["requires_preview"] is True
    assert plan["risk_level"] == "high"