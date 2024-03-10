# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import inspect
from collections.abc import Awaitable, Callable

import pydantic

from .messages import Response, ResultType

type MethodFnType = Callable[..., Awaitable[Response | ResultType] | Response | ResultType]


class Method:
    __slots__ = ("_fn", "_signature", "_model", "param_style")

    POSITIONAL = "positional"
    NAMED = "named"
    POSITIONAL_OR_NAMED = "positional_or_named"

    _fn: MethodFnType
    _signature: inspect.Signature
    _model: type[pydantic.BaseModel]
    param_style: str

    def __init__(self, fn: MethodFnType):
        super().__init__()
        self._fn = fn
        self._signature = inspect.signature(self._fn)
        self.param_style = _check_param_style(self._fn, self._signature)
        self._model = _model_from_signature(
            self._fn,
            self._signature,
        )

    @property
    def name(self):
        return self._fn.__name__

    def validate(self, *args, **kwargs):
        # Signature.bind() is useful for two reasons: first, validates that
        # args and kwargs are valid parameters for our method- for example,
        # keyword-only arguments must appear in kwargs. Second, it matches up
        # the names for both positional and named args with the given values,
        # which gives us a nice dictionary to pass on to Pydantic.
        try:
            bound = self._signature.bind(*args, **kwargs)
        except TypeError as err:
            msg = f"Invalid invocation for {self.name}(): {err}"
            raise MethodValidationError(msg) from err

        # BaseModel.validate() does actual *type* validation on the passed
        # arguments. Signature verifies the *shape*, this verifies the *value*.
        try:
            validated = self._model.model_validate(bound.arguments)
        except pydantic.ValidationError as err:
            msg = f"Invalid arguments for {self.name}(): {err}"
            raise MethodValidationError(msg) from err

        # Since Pydantic will do type coercion, the values in bound need to be
        # updated with the possibly coerced values.
        for k in validated.model_fields_set:
            bound.arguments[k] = getattr(validated, k)

        return bound


class InvalidMethodError(TypeError):
    pass


class MethodValidationError(ValueError):
    pass


def _check_param_style(fn: MethodFnType, sig: inspect.Signature):
    """Checks that the function has either named arguments or positional
    arguments, but not both.

    JSON-RPC requires that Request.params is either an Array (for positional
    parameters) or an Object (for named parameters), whereas Python is a bit
    more loose.
    """
    has_pos_only = False
    has_kw_only = False
    for p in sig.parameters.values():
        if p.kind in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.VAR_KEYWORD):
            has_kw_only = True
        elif p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.VAR_POSITIONAL):
            has_pos_only = True

    if has_pos_only and has_kw_only:
        msg = f"JSON-RPC method {fn.__name__}() can not have both positional and named arguments."
        raise InvalidMethodError(msg)

    if has_kw_only:
        return Method.NAMED
    if has_pos_only:
        return Method.POSITIONAL
    return Method.POSITIONAL_OR_NAMED


def _model_from_signature(fn: MethodFnType, sig: inspect.Signature):
    fields = {}

    for param_name, param in sig.parameters.items():
        if param.annotation == param.empty:
            msg = f"Missing type annotation for parameter {param_name} of method {fn.__name__}(). Use jsonrpc.ValueType to accept any valid JSON."
            raise InvalidMethodError(msg)

        default = param.default if param.default is not param.empty else ...
        fields[param_name] = (param.annotation, default)

    try:
        model = pydantic.create_model(
            fn.__name__,
            __config__=None,
            __doc__=None,
            __base__=None,
            __module__=fn.__module__,
            __validators__=None,
            __cls_kwargs__=None,
            **fields,
        )
    except pydantic.PydanticUserError as err:
        msg = f"Failed to create validation model for {fn.__name__}()"
        raise InvalidMethodError(msg) from err

    return model
