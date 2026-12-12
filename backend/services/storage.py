from __future__ import annotations

import uuid
from pathlib import Path

from services.errors import UnsafePathError


def ensure_inside(root: Path, candidate: Path) -> Path:
    root_resolved = root.resolve()
    target = candidate.resolve()
    if not target.is_relative_to(root_resolved):
        raise UnsafePathError("Refusing to touch a path outside the document storage directory.")
    return target


def allocate_pdf_path(root: Path) -> tuple[Path, str]:
    root.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4()}.pdf"
    path = ensure_inside(root, root / stored_filename)
    return path, stored_filename


def remove_stored_file(root: Path, file_path: str | Path) -> bool:
    if not file_path:
        return False
    target = ensure_inside(root, Path(file_path))
    if target.is_file():
        target.unlink()
        return True
    return False
