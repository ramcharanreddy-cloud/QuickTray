import shutil
import subprocess
import sys
import msvcrt
from pathlib import Path

from checksums import generate

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist" / "selfbuild"
WORK = ROOT / "build" / "selfbuild"


def build(mode):
    specs = {
        "desktop": "QuickTray.spec",
        "portable": "QuickTray-Portable.spec",
    }

    if mode not in specs:
        raise ValueError("Invalid build mode")

    current = DIST / mode
    staging = DIST / "_staging" / mode
    recovery = DIST / "_recovery" / mode

    recovery.parent.mkdir(parents=True, exist_ok=True)
    staging.parent.mkdir(parents=True, exist_ok=True)

    # Recover an interrupted replacement.
    if recovery.exists():
        if not current.exists():
            recovery.rename(current)
            print("Previous build restored.")
        else:
            raise RuntimeError(
                f"Recovery directory requires inspection: {recovery}"
            )

    if staging.exists():
        shutil.rmtree(staging)

    staging.mkdir(parents=True)

    try:
        subprocess.run(
            [
                sys.executable,
                "-m", "PyInstaller",
                "--noconfirm",
                "--distpath", str(staging),
                "--workpath", str(WORK / mode),
                specs[mode],
            ],
            cwd=ROOT,
            check=True,
        )

        output = (
            staging / "QuickTray"
            if mode == "desktop"
            else staging
        )

        exe = output / "QuickTray.exe"

        if not exe.is_file() or exe.stat().st_size == 0:
            raise RuntimeError("Executable validation failed")

        generate(output, mode)

        print("Staged build validated.")

        # Preserve the existing build before promotion.
        if current.exists():
            current.rename(recovery)

        try:
            staging.rename(current)
        except BaseException:
            if recovery.exists() and not current.exists():
                recovery.rename(current)
                print("Previous build restored.")
            raise

        print("New build promoted successfully.")

        if recovery.exists():
            try:
                shutil.rmtree(recovery)
            except OSError as exc:
                print(f"WARNING: Recovery cleanup failed: {exc}")

    finally:
        if staging.exists():
            try:
                shutil.rmtree(staging)
            except OSError as exc:
                print(f"WARNING: Staging cleanup failed: {exc}")


def main():
    DIST.mkdir(parents=True, exist_ok=True)

    # Prevent simultaneous build transactions.
    with (DIST / ".build.lock").open("a+b") as lock:
        lock.seek(0)
        lock.write(b"0")
        lock.flush()
        lock.seek(0)

        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError("Another build is already running")

        try:
            build(sys.argv[1])
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"BUILD FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
