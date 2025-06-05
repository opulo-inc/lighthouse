# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from .app_runner import AppRunner


def main():
    runner = AppRunner()
    runner.main()


if __name__ == "__main__":
    main()
