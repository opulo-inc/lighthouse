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
        print(" Interrupted\n")
        try:
            app.stop()
        except Exception:  # noqa: BLE001
            logging.exception("unexpected, unhandled error while stopping app")

    except Exception:  # noqa: BLE001
        logging.exception("unexpected, unhandled error while running app")

    logging.flush()


if __name__ == "__main__":
    main()
