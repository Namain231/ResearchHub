from pathlib import Path

import pytest

from services.errors import UnsafePathError
from services.storage import allocate_pdf_path, remove_stored_file


def test_allocated_names_stay_inside_storage(tmp_path: Path):
    path, stored = allocate_pdf_path(tmp_path)
    assert path.parent == tmp_path.resolve()
    assert stored.endswith(".pdf")
    assert ".." not in stored


def test_delete_refuses_paths_outside_storage(tmp_path: Path):
    root = tmp_path / "storage"
    root.mkdir()
    secret = tmp_path / "secret.pdf"
    secret.write_bytes(b"keep")
    with pytest.raises(UnsafePathError):
        remove_stored_file(root, root / ".." / "secret.pdf")
    assert secret.exists()
