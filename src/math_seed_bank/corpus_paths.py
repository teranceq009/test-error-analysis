"""Resolve reviewed photo references with or without the private photographs."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


def source_image_path(root: Path, photo_number: int) -> Path:
    """Use local photos when present, otherwise use the public paper inventory.

    An existing photo directory must be complete: missing or duplicate images
    are errors, rather than reasons to silently use the metadata fallback.
    """
    directory = root / "upright_images"
    pattern = f"{photo_number:02d}_*.jpg"
    if directory.exists():
        matches = sorted(directory.glob(pattern))
    else:
        references = set()
        for path in (root / "data" / "papers").glob("*.json"):
            paper = json.loads(path.read_text(encoding="utf-8"))
            references.add(paper["source_image"])
            references.update((paper.get("page_images") or {}).values())
        matches = []
        for reference in sorted(references):
            path = PurePosixPath(reference)
            if path.parts[:1] != ("upright_images",) or len(path.parts) != 2:
                raise ValueError(f"Invalid repository-relative photo reference: {reference}")
            if path.match(pattern):
                matches.append(root / reference)
    if len(matches) != 1:
        raise ValueError(f"Expected one photo reference for {pattern}, found {len(matches)}")
    return matches[0]
