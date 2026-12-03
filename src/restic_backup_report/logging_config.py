import logging
import logging.handlers
from pathlib import Path


def setup_logging(debug: bool = False) -> None:

    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.handlers.SysLogHandler(address = '/var/log/syslog')
        ],
        force=True
    )