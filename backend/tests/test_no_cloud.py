from pathlib import Path


def test_backend_does_not_import_cloud_sdks():
    root = Path(__file__).resolve().parents[1]
    banned = [
        "import openai",
        "from openai",
        "import anthropic",
        "api.openai.com",
        "generativelanguage.googleapis.com",
    ]
    for path in root.rglob("*.py"):
        if "tests" in path.parts or ".venv" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for needle in banned:
            assert needle not in text, f"{needle} found in {path}"


def test_frontend_source_has_no_runtime_cdn():
    root = Path(__file__).resolve().parents[2] / "frontend"
    banned = ["cdn.jsdelivr", "unpkg.com", "fonts.googleapis", "fonts.gstatic", "cdnjs.cloudflare"]
    for path in list(root.glob("index.html")) + list((root / "src").rglob("*")):
        if path.suffix not in {".ts", ".tsx", ".css", ".html"}:
            continue
        text = path.read_text(encoding="utf-8")
        for needle in banned:
            assert needle not in text, f"{needle} found in {path}"
