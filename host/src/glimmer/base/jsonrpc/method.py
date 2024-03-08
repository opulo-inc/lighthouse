# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import inspect

import pydantic


class Method:
    def __init__(self, fn):
        super().__init__()
        self._fn = fn
        self._signature = inspect.signature(self._fn)
        self._model = _model_from_signature(
            self._signature,
            self._fn.__name__,
            self._fn.__module__,
        )

    def validate(self, *args, **kwargs):
        bound = self._signature.bind(*args, **kwargs)
        validated = self._model(**bound.arguments)
        return validated


def _model_from_signature(sig: inspect.Signature, name: str, module: str):
    fields = {
        param_name: (param.annotation, param.default if param.default is not param.empty else ...)
        for param_name, param in sig.parameters.items()
    }

    model = pydantic.create_model(
        name,
        __config__=None,
        __doc__=None,
        __base__=None,
        __module__=module,
        __validators__=None,
        __cls_kwargs__=None,
        **fields,
    )

    return model
