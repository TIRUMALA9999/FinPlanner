from app.agents.events import chunk_text, friendly_tool_status


def test_friendly_tool_status_hides_tool_name():
    assert friendly_tool_status("get_balance") == (
        "Checking your balance..."
    )
    assert friendly_tool_status("generate_image") == (
        "Generating your image..."
    )
    assert friendly_tool_status("unknown_tool") == (
        "Checking your information..."
    )


def test_chunk_text_preserves_full_answer():
    text = "Your total balance is one thousand rupees today."

    chunks = chunk_text(text, words_per_chunk=3)

    assert "".join(chunks) == text
    assert len(chunks) > 1