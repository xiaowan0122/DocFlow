"""ZIP/RAR archive extraction utilities."""

import os
import tempfile
import zipfile
import shutil
from typing import List


def extract_archive(file_path: str, target_dir: str) -> List[str]:
    """
    Extract a ZIP or RAR archive to a target directory.
    Returns a sorted list of extracted file paths.
    """
    os.makedirs(target_dir, exist_ok=True)

    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".zip":
        return _extract_zip(file_path, target_dir)
    elif ext == ".rar":
        return _extract_rar(file_path, target_dir)
    else:
        raise ValueError(f"Unsupported archive format: {ext}")


def _extract_zip(file_path: str, target_dir: str) -> List[str]:
    """Extract a ZIP file."""
    extracted = []
    with zipfile.ZipFile(file_path, "r") as zf:
        for member in zf.namelist():
            # Skip directories and non-image files
            if member.endswith("/"):
                continue
            ext = os.path.splitext(member)[1].lower()
            if ext not in (".jpg", ".jpeg", ".png"):
                continue
            zf.extract(member, target_dir)
            extracted.append(os.path.join(target_dir, member))
    return sorted(extracted)


def _extract_rar(file_path: str, target_dir: str) -> List[str]:
    """
    Extract a RAR file using rarfile library if available.
    Falls back to system `unrar` command.
    """
    try:
        import rarfile
        extracted = []
        with rarfile.RarFile(file_path, "r") as rf:
            for member in rf.namelist():
                if member.endswith("/"):
                    continue
                ext = os.path.splitext(member)[1].lower()
                if ext not in (".jpg", ".jpeg", ".png"):
                    continue
                rf.extract(member, target_dir)
                extracted.append(os.path.join(target_dir, member))
        return sorted(extracted)
    except ImportError:
        pass

    # Fallback: try unrar command
    import subprocess
    result = subprocess.run(
        ["unrar", "x", "-o+", file_path, target_dir],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"RAR extraction failed: {result.stderr}")

    extracted = []
    for root, dirs, files in os.walk(target_dir):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in (".jpg", ".jpeg", ".png"):
                extracted.append(os.path.join(root, f))
    return sorted(extracted)


def is_archive_file(filename: str) -> bool:
    """Check if filename indicates an archive."""
    ext = os.path.splitext(filename)[1].lower()
    return ext in (".zip", ".rar")
