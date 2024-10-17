# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import sys

from glimmer.common import logging

from .app import App


def main():
    enable_repl = "--enable-repl" in sys.argv

    app = App()

    try:
        app.setup(enable_repl=enable_repl)
        app.start()
        app.run()

    except KeyboardInterrupt:
        logging.info("interrupted")

    except Exception:  # noqa: BLE001
        logging.exception("unexpected, unhandled error while running app")

    finally:
        _attempt_stop(app)

    logging.flush()


def _attempt_stop(app):
    try:
        app.stop()
    except Exception:  # noqa: BLE001
        logging.exception("unexpected, unhandled error while stopping app")


if __name__ == "__main__":
    main()
