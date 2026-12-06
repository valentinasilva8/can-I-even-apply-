"""Embedding calls use the production route, the price table, and the budget stop."""
import pytest

from app.llm import CostLimit, embed_texts


def _vertex_cfg(prices=None):
    return {
        "llm": {
            "route": "vertex_ai",
            "vertex_project": "valentinas-project-ieor4570",
            "vertex_location": "global",
            "models": {"embedding": "gemini-embedding-2"},
        },
        "prices": {"gemini-embedding-2": {"input": 0.20, "output": 0.0}} if prices is None else prices,
    }


class _Usage:
    prompt_tokens = 1000
    completion_tokens = 0
    total_tokens = 1000


class _Response:
    data = [{"index": 0, "embedding": [0.25, 0.5]}]
    usage = _Usage()


def test_embed_uses_vertex_route_and_the_price_table(monkeypatch):
    import litellm

    calls = []

    def embedding(**kwargs):
        calls.append(kwargs)
        return _Response()

    monkeypatch.setattr(litellm, "embedding", embedding)
    result = embed_texts(_vertex_cfg(), ["OPT is permission to work in a related job."])
    assert len(calls) == 1
    sent = calls[0]
    assert sent["model"] == "vertex_ai/gemini-embedding-2"
    assert sent["vertex_project"] == "valentinas-project-ieor4570"
    assert sent["vertex_location"] == "global"
    assert "api_key" not in sent
    assert result["vectors"] == [[0.25, 0.5]]
    assert result["model"] == "vertex_ai/gemini-embedding-2"
    assert result["input_tokens"] == 1000
    assert result["cost_usd"] == pytest.approx(1000 / 1_000_000 * 0.20)


def test_vertex_sends_one_input_when_the_response_has_one_vector(monkeypatch):
    """gemini-embedding-2 on vertex_ai returns one vector per request, even for several inputs."""
    import litellm

    calls = []

    def embedding(**kwargs):
        calls.append(kwargs["input"])

        class Response:
            data = [{"index": 0, "embedding": [float(len(calls))]}]
            usage = _Usage()

        return Response()

    monkeypatch.setattr(litellm, "embedding", embedding)
    result = embed_texts(_vertex_cfg(), ["one", "two", "three"])
    assert calls == [["one"], ["two"], ["three"]]
    assert result["vectors"] == [[1.0], [2.0], [3.0]]


def test_gemini_still_sends_the_whole_list_in_one_request(monkeypatch):
    import litellm

    calls = []

    def embedding(**kwargs):
        calls.append(kwargs["input"])

        class Response:
            data = [
                {"index": 0, "embedding": [1.0]},
                {"index": 1, "embedding": [2.0]},
                {"index": 2, "embedding": [3.0]},
            ]
            usage = _Usage()

        return Response()

    monkeypatch.setattr(litellm, "embedding", embedding)
    cfg = {
        "llm": {"route": "gemini", "models": {"embedding": "gemini-embedding-2"}},
        "gemini": {"api_key": "test-key"},
        "prices": {"gemini-embedding-2": {"input": 0.20, "output": 0.0}},
    }
    result = embed_texts(cfg, ["one", "two", "three"])
    assert calls == [["one", "two", "three"]]
    assert result["vectors"] == [[1.0], [2.0], [3.0]]


def test_embed_stops_before_the_call_when_the_estimate_is_over_budget(monkeypatch):
    import litellm

    def embedding(**kwargs):
        raise AssertionError("the embedding API was called")

    monkeypatch.setattr(litellm, "embedding", embedding)
    monkeypatch.setattr("app.llm.estimate_tokens", lambda text: 50_000_000)
    with pytest.raises(CostLimit):
        embed_texts(_vertex_cfg(), ["OPT"])


def test_embed_stops_when_the_price_table_has_no_row(monkeypatch):
    import litellm

    def embedding(**kwargs):
        raise AssertionError("the embedding API was called")

    monkeypatch.setattr(litellm, "embedding", embedding)
    with pytest.raises(CostLimit):
        embed_texts(_vertex_cfg(prices={}), ["OPT"])
