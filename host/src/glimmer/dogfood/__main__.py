# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import logging

from .app import DogfoodApp


def main():
    app = DogfoodApp()

    try:
        app.run_once()

    except KeyboardInterrupt:
        logging.info("interrupted")

    except Exception:  # noqa: BLE001
        logging.exception("unexpected, unhandled error while running app")

    logging.flush()


if __name__ == "__main__":
    main()
