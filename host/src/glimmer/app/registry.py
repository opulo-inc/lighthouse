# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Global instance of Registry to allow subsystems to find one another."""

from glimmer.common.registry import Registry

REGISTRY = Registry()
