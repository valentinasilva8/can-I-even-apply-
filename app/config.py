"""Loads settings from a config file. Never from environment variables.

The first file that exists wins:
  /secrets/config.yaml   Secret Manager mount (D-017), only used if a secret is ever needed in production
  ./config.yaml          local dev and evals, gitignored, holds the Gemini API key
  ./config.prod.yaml     committed, copied into the image, holds no secret (D-045)
"""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATHS = [Path("/secrets/config.yaml"), ROOT / "config.yaml", ROOT / "config.prod.yaml"]
IN_IMAGE_CONFIG = ROOT / "config.prod.yaml"
SECRET_KEY_RE = re.compile(r"(api_?key|secret|token|password|credential|private_?key)", re.I)
PLACEHOLDER_RE = re.compile(r"^(YOUR_|/absolute/path/)|^$")


class ConfigError(RuntimeError):
    pass


def find_secret_fields(node, path=""):
    """Paths of fields that look like credentials and hold a real (non-placeholder) value."""
    found = []
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}" if path else str(k)
            if SECRET_KEY_RE.search(str(k)) and not isinstance(v, (dict, list)) and v is not None \
                    and not PLACEHOLDER_RE.search(str(v)):
                found.append(p)
            found += find_secret_fields(v, p)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            found += find_secret_fields(v, f"{path}[{i}]")
    return found


def load_config(paths=None):
    """Returns (config dict, path it came from). Raises ConfigError if no file exists or the
    committed in-image file contains a credential."""
    for p in paths or CONFIG_PATHS:
        p = Path(p)
        if p.is_file():
            with open(p) as f:
                cfg = yaml.safe_load(f) or {}
            if p.resolve() == IN_IMAGE_CONFIG.resolve():
                bad = find_secret_fields(cfg)
                if bad:
                    raise ConfigError(f"{p.name} is committed and shipped in the image; remove secret fields: {bad}")
            return cfg, p
    raise ConfigError("no config file found in: " + ", ".join(str(p) for p in (paths or CONFIG_PATHS)))


def config_source_label(path):
    path = Path(path)
    if str(path).startswith("/secrets/"):
        return "secret-mount"
    if path.name == "config.prod.yaml":
        return "in-image"
    return "local"
