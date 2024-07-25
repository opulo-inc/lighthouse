# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import logging

from .app import App


def main():
    app = App()

    try:
        app.setup()
        app.start()
        app.run()

    except KeyboardInterrupt:
        logging.info("interrupted")
        _attempt_stop(app)

    except Exception:  # noqa: BLE001
        logging.exception("unexpected, unhandled error while running app")
        _attempt_stop(app)

    logging.flush()


def _attempt_stop(app):
    try:
        app.stop()
    except Exception:  # noqa: BLE001
        logging.exception("unexpected, unhandled error while stopping app")


if __name__ == "__main__":
    main()
