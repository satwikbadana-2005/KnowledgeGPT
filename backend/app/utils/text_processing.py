import hashlib
import re
from pathlib import Path
from typing import Iterable


def sanitize_filename(filename: str) -> str:
    """Return a filesystem-safe filename preserving the extension."""
    name = Path(filename).name.strip()
    if not name:
        return "document.txt"
    # Replace unsafe characters with underscore
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "document.txt"


def disambiguate_filename(filename: str, existing_filenames: Iterable[str]) -> str:
    """Append a numeric suffix if filename already exists (case-insensitive)."""
    existing_lower = {name.lower() for name in existing_filenames}
    if filename.lower() not in existing_lower:
        return filename

    path = Path(filename)
    stem = path.stem
    suffix = path.suffix
    counter = 2
    while True:
        candidate = f"{stem} ({counter}){suffix}"
        if candidate.lower() not in existing_lower:
            return candidate
        counter += 1


def clean_extracted_text(text: str) -> str:
    """Normalize extracted document text without destroying paragraph breaks."""
    if not text:
        return ""
    # Normalize line endings and remove null bytes
    normalized = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    # Collapse excessive horizontal whitespace while keeping single spaces
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]
    # Collapse >2 consecutive blank lines into 2 newlines
    joined = "\n".join(lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
