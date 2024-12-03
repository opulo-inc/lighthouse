# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from rich import print

from . import globals as settings


def _main():
    data = settings.load().unwrap()
    print(data)


if __name__ == "__main__":
    _main()
