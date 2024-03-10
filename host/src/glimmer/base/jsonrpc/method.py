# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import inspect
from collections.abc import Awaitable, Callable

import pydantic

from .messages import Response, ResultType

type MethodType = Callable[..., Awaitable[Response | ResultType] | Response | ResultType]


class Method:
    POSITIONAL = "positional"
    NAMED = "named"
    POSITIONAL_OR_NAMED = "positional_or_named"

    _fn: MethodType
    _signature: inspect.Signature
    _model: type[pydantic.BaseModel]
    param_style: str = POSITIONAL_OR_NAMED

    def __init__(self, fn: MethodType):
        super().__init__()
        self._fn = fn
        self._signature = inspect.signature(self._fn)
        self._check_param_style()
        self._model = _model_from_signature(
            self._signature,
            self._fn.__name__,
            self._fn.__module__,
        )

    def _check_param_style(self):
        """Checks that the method has either named arguments or positional
        arguments, but not both.

        JSON-RPC requires that Request.params is either an Array (for positional
        parameters) or an Object (for named parameters), whereas Python is a bit
        more loose.
        """
        has_pos_only = False
        has_kw_only = False
        for p in self._signature.parameters.values():
            if p.kind in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.VAR_KEYWORD):
                has_kw_only = True
            elif p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.VAR_POSITIONAL):
                has_pos_only = True

        if has_pos_only and has_kw_only:
            msg = "JSON-RPC method {self._fn!r} can not have both positional and named arguments."
            raise ValueError(msg)

        if has_kw_only:
            self.param_style = Method.NAMED
        elif has_pos_only:
            self.param_style = Method.POSITIONAL
        else:
            self.param_style = Method.POSITIONAL_OR_NAMED

    def validate(self, *args, **kwargs):
        # Signature.bind() is useful for two reasons: first, validates that
        # args and kwargs are valid parameters for our method- for example,
        # keyword-only arguments must appear in kwargs. Second, it matches up
        # the names for both positional and named args with the given values,
        # which gives us a nice dictionary to pass on to Pydantic.
        bound = self._signature.bind(*args, **kwargs)

        # BaseModel.validate() does actual *type* validation on the passed
        # arguments. Signature verifies the *shape*, this verifies the *value*.
        validated = self._model.model_validate(bound.arguments)

        # Since Pydantic will do type coercion, the values in bound need to be
        # updated with the possibly coerced values.
        for k in validated.model_fields_set:
            bound.arguments[k] = getattr(validated, k)

        return bound


def _model_from_signature(sig: inspect.Signature, name: str, module: str):
    fields = {}

    for param_name, param in sig.parameters.items():
        if param.annotation == param.empty:
            msg = "Missing type annotation for parameter {param_name} of method {self._fn!r}. Use jsonrpc.ValueType to accept any valid JSON."
            raise ValueError(msg)

        default = param.default if param.default is not param.empty else ...
        fields[param_name] = (param.annotation, default)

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
