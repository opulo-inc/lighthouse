# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.dogfood.main.runtime import Runtime

from .runtime_delegate import DogfoodRuntimeDelegate


def main():
    delegate = DogfoodRuntimeDelegate()
    runtime = Runtime(delegate=delegate)
    runtime.main()
