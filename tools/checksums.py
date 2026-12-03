import hashlib
import sys
from pathlib import Path


def generate(directory, mode):
    root = Path(directory).resolve()
    manifest = root / "SHA256SUMS.txt"
    temporary = root / "SHA256SUMS.tmp"

    if not (root / "QuickTray.exe").is_file():
        raise FileNotFoundError("QuickTray.exe not found")

    if mode == "desktop":
        if not (root / "_internal").is_dir():
            raise FileNotFoundError("Runtime directory missing")

        files = sorted(
            p for p in root.rglob("*")
            if p.is_file() and p not in (manifest, temporary)
        )
    elif mode == "portable":
        files = [root / "QuickTray.exe"]
    else:
        raise ValueError("Invalid build mode")

    lines = []

    for path in files:
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()

        relative = path.relative_to(root).as_posix()
        lines.append(f"{digest}  {relative}\n")

    try:
        temporary.write_text("".join(lines), encoding="utf-8")
        temporary.replace(manifest)
    finally:
        temporary.unlink(missing_ok=True)

    print(f"SHA-256 generated for {len(files)} file(s).")


if __name__ == "__main__":
    generate(sys.argv[1], sys.argv[2])
