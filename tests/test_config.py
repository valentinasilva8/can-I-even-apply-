"""Config files, no secrets in the shipped file (D-045), route settings (D-044)."""
import pytest
import yaml

from app import config as C
from app.llm import ensure_budget, model_id, model_name, route_kwargs

# Steps that call a model. A missing price row raises "no price for {step}".
PRICED_STEPS = ("classifier", "orchestrator", "text2sql", "router", "guidance", "embedding")


def test_prod_config_holds_no_secret_and_uses_vertex():
    cfg = yaml.safe_load(C.IN_IMAGE_CONFIG.read_text())
    assert C.find_secret_fields(cfg) == []
    assert cfg["llm"]["route"] == "vertex_ai" and cfg["llm"]["vertex_location"] == "global"
    assert "gemini" not in cfg
    assert route_kwargs(cfg) == {"vertex_project": "valentinas-project-ieor4570", "vertex_location": "global"}
    assert model_name(cfg, "chat") == "vertex_ai/gemini-3.8-flash"
    assert model_name(cfg, "embedding") == "vertex_ai/gemini-embedding-2"
    assert cfg["orchestrator"]["enabled"] is False


def test_example_has_placeholders_only():
    cfg = yaml.safe_load((C.ROOT / "config.yaml.example").read_text())
    assert C.find_secret_fields(cfg) == []
    assert cfg["gemini"]["api_key"].startswith("YOUR_")


def test_secret_detection():
    assert C.find_secret_fields({"gemini": {"api_key": "AIzaReal"}}) == ["gemini.api_key"]
    assert C.find_secret_fields({"x": [{"token": "abc"}]}) == ["x[0].token"]
    assert C.find_secret_fields({"gemini": {"api_key": "YOUR_GEMINI_API_KEY"}}) == []


def test_first_existing_file_wins(tmp_path):
    a, b = tmp_path / "a.yaml", tmp_path / "b.yaml"
    b.write_text("x: 2\n")
    assert C.load_config([a, b]) == ({"x": 2}, b)
    a.write_text("x: 1\n")
    assert C.load_config([a, b])[0] == {"x": 1}
    with pytest.raises(C.ConfigError):
        C.load_config([tmp_path / "missing.yaml"])


def test_loader_refuses_secret_in_shipped_file(tmp_path, monkeypatch):
    shipped = tmp_path / "config.prod.yaml"
    shipped.write_text("gemini:\n  api_key: AIzaSomethingReal\n")
    monkeypatch.setattr(C, "IN_IMAGE_CONFIG", shipped)
    with pytest.raises(C.ConfigError, match="secret"):
        C.load_config([shipped])


def test_gemini_route_needs_a_real_key():
    cfg = {"llm": {"route": "gemini", "models": {"chat": "gemini-3.8-flash"}}, "gemini": {"api_key": "YOUR_KEY"}}
    with pytest.raises(C.ConfigError):
        route_kwargs(cfg)
    cfg["gemini"]["api_key"] = "k"
    assert route_kwargs(cfg) == {"api_key": "k"}
    assert model_name(cfg, "chat") == "gemini/gemini-3.8-flash"


def test_prod_config_prices_every_pipeline_step():
    cfg = yaml.safe_load(C.IN_IMAGE_CONFIG.read_text())
    models = cfg["llm"]["models"]
    prices = cfg["prices"]
    for step in PRICED_STEPS:
        model = models[step]
        assert model_id(model_name(cfg, step)) == model
        assert isinstance(prices.get(model), dict), f"no price for {step} ({model})"
        assert "input" in prices[model] and "output" in prices[model]
        assert ensure_budget(cfg, step, 1, 1000, 100) > 0


def test_dockerignore_keeps_local_config_out_of_the_image():
    lines = (C.ROOT / ".dockerignore").read_text().splitlines()
    assert "config.yaml" in lines
    assert "config.yaml" in (C.ROOT / ".gitignore").read_text().splitlines()
