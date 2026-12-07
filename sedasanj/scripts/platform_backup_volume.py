"""Validate a signed volume tar before a privileged volume restore."""

from __future__ import annotations

import sys
import tarfile
from pathlib import PurePosixPath


def verify_volume(name: str) -> None:
    with tarfile.open(name, mode="r|") as archive:
        seen = set()
        for member in archive:
            path = PurePosixPath(member.name)
            if (
                path.is_absolute()
                or ".." in path.parts
                or path in seen
                or not (member.isfile() or member.isdir())
            ):
                raise ValueError("invalid volume member")
            seen.add(path)


if __name__ == "__main__":
    verify_volume(sys.argv[1])
