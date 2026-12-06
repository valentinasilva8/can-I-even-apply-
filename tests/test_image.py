"""The Cloud Run image has to contain the files POST /check reads."""
from pathlib import Path

from app.config import ROOT
from app.main import DEMO_CARDS
from app.pipeline.classifier import POOL_PATH, SETS_PATH


def _ignore_patterns(text: str) -> list[str]:
    patterns = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line.rstrip("/"))
    return patterns


def _matches(pattern: str, path: str) -> bool:
    """True when a .dockerignore pattern excludes this repo-relative path or a parent."""
    from fnmatch import fnmatch

    parts = path.split("/")
    candidates = [path]
    candidates.extend("/".join(parts[:i]) for i in range(1, len(parts)))
    names = [candidate.split("/")[-1] for candidate in candidates]
    anchored = "/" in pattern or pattern.startswith("**/")
    for candidate, name in zip(candidates, names):
        if pattern.startswith("**/"):
            rest = pattern[3:]
            if candidate == rest or candidate.endswith("/" + rest) or fnmatch(name, rest):
                return True
            continue
        if anchored:
            if fnmatch(candidate, pattern):
                return True
            continue
        if fnmatch(name, pattern):
            return True
    return False


def _ignored(path: str, patterns: list[str]) -> bool:
    return any(_matches(pattern, path) for pattern in patterns)


def _copy_destinations(dockerfile: str, root: Path, patterns: list[str]) -> set[str]:
    """Repo-relative paths a COPY line places in the image, after .dockerignore."""
    copied = set()
    for raw in dockerfile.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line.startswith("COPY "):
            continue
        tokens = [token for token in line.split()[1:] if not token.startswith("--")]
        if len(tokens) < 2:
            continue
        dest, sources = tokens[-1], tokens[:-1]
        dest_dir = dest.endswith("/")
        for src in sources:
            src_norm = src.rstrip("/")
            src_path = root / src_norm
            directory = src.endswith("/") or src_path.is_dir()
            if directory:
                if not src_path.is_dir():
                    continue
                for file in src_path.rglob("*"):
                    if not file.is_file():
                        continue
                    rel = f"{dest.rstrip('/')}/{file.relative_to(src_path).as_posix()}"
                    if not _ignored(rel, patterns):
                        copied.add(rel)
                continue
            placed = f"{dest}{Path(src_norm).name}" if dest_dir else dest
            if not _ignored(placed, patterns):
                copied.add(placed)
    return copied


def test_dockerignore_does_not_drop_the_check_files():
    assert _ignored("README.md", ["*.md"])
    assert _ignored("docs/notes.md", ["*.md"])
    assert _ignored("tests/test_image.py", ["tests"])
    assert _ignored("app/__pycache__/x.pyc", ["**/__pycache__"])
    assert not _ignored("evals/datasets/fewshot_sets.json", ["*.md", "tests", "config.yaml"])
    assert not _ignored("data/demo_cards/open.json", ["*.md", "data/build"])

    patterns = _ignore_patterns((ROOT / ".dockerignore").read_text(encoding="utf-8"))
    for rel in (
        SETS_PATH.relative_to(ROOT).as_posix(),
        POOL_PATH.relative_to(ROOT).as_posix(),
        "evals/__init__.py",
        "evals/fewshot.py",
    ):
        assert not _ignored(rel, patterns), rel
    cards = sorted(DEMO_CARDS.glob("*.json"))
    assert cards
    for path in cards:
        assert not _ignored(path.relative_to(ROOT).as_posix(), patterns)


def test_image_copies_fewshot_files_and_demo_cards():
    """COPY lands the files at the paths the classifier and the sample buttons read."""
    patterns = _ignore_patterns((ROOT / ".dockerignore").read_text(encoding="utf-8"))
    copied = _copy_destinations((ROOT / "Dockerfile").read_text(encoding="utf-8"), ROOT, patterns)
    required = {
        SETS_PATH.relative_to(ROOT).as_posix(),
        POOL_PATH.relative_to(ROOT).as_posix(),
        "evals/__init__.py",
        "evals/fewshot.py",
    }
    cards = sorted(path.relative_to(ROOT).as_posix() for path in DEMO_CARDS.glob("*.json"))
    assert len(cards) >= 4
    required.update(cards)
    for rel in required:
        assert (ROOT / rel).is_file(), rel
        assert rel in copied, rel
