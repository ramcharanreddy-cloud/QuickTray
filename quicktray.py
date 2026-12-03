import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler


def main():
    try:
        log_dir = Path(os.environ["LOCALAPPDATA"]) / "QuickTray" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        handler = RotatingFileHandler(
            log_dir / "startup.log",
            maxBytes=256 * 1024,
            backupCount=1,
            encoding="utf-8",
        )

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
            handlers=[handler],
        )
    except (OSError, KeyError):
        logging.basicConfig(handlers=[logging.NullHandler()])

    logging.info("QuickTray initialization started")

    try:
        from core.windows import main as run
        run()
    except Exception:
        logging.exception("QuickTray initialization failed")
        raise


if __name__ == "__main__":
    main()
