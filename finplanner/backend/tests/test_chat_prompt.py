from app.api.v1.endpoints.chat import _build_prompt_from_hits


def make_hits():
    return [
        {
            "filename": "policy.pdf",
            "chunk_index": 3,
            "text": "Meals above 5000 need manager approval.",
        }
    ]


def test_prompt_forbids_inline_citations():
    prompt = _build_prompt_from_hits("What is the meal limit?", make_hits())
    assert "Do not include citations, filenames, or chunk IDs" in prompt
    assert "Cite sources like" not in prompt


def test_prompt_includes_context_and_question():
    prompt = _build_prompt_from_hits("What is the meal limit?", make_hits())
    assert "Meals above 5000 need manager approval." in prompt
    assert "Question: What is the meal limit?" in prompt


def test_prompt_asks_for_single_paragraph():
    prompt = _build_prompt_from_hits("What is the meal limit?", make_hits())
    assert "one flowing paragraph" in prompt
    assert "Do not use bullet points" in prompt