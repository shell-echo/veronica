"""Private repository scratch for offline fixtures, never a native run root."""
from pathlib import Path


def private_parent(root: Path) -> Path:
    parent = root / "plans/contract_foundation/.checks/pr11-offline-tests"
    paths = (parent, *parent.parents)
    if not root.is_absolute() or root.resolve() != root or any(p.is_symlink() for p in paths):
        raise ValueError("offline scratch must have no symlink ancestors")
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(p.is_symlink() for p in paths) or not parent.resolve().is_relative_to(root):
        raise ValueError("offline scratch escaped the repository")
    return parent
