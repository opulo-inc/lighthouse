# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import inspect
from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Self, override

import pydantic

from .errors import (
    InvalidParameterBindingError,
    InvalidParameterNameError,
    InvalidParameterValueError,
    InvalidSyncAsyncMethodError,
    InvalidValidationModelError,
    MissingParameterAnnotationError,
)
from .messages import ParameterValues, Response, Result

type MethodFnReturn = Response | Result
type AsyncMethodFn = Callable[..., Awaitable[MethodFnReturn]]
type AsyncGeneratorMethodFn = Callable[..., AsyncGenerator]
type SyncMethodFn = Callable[..., MethodFnReturn]
type MethodFn = AsyncMethodFn | SyncMethodFn
type JSONSchema = dict[str, Any]
type Method = AsyncMethod | SyncMethod


@dataclass(slots=True, frozen=True)
class BaseMethod[M: SyncMethodFn | AsyncMethodFn]:
    name: str
    fn: M
    signature: inspect.Signature = field(repr=False)
    model: type[pydantic.BaseModel] = field(repr=False)

    @classmethod
    def create(cls, fn: M, *, name: str | None = None) -> Self:
        if name is None:
            name = fn.__name__

        signature = inspect.signature(fn, follow_wrapped=True, eval_str=True)

        model = model_from_signature(
            name=name,
            fn=fn,
            signature=signature,
        )

        return cls(
            fn=fn,
            name=name,
            signature=signature,
            model=model,
        )

    def schema(self) -> JSONSchema:
        schema = self.model.model_json_schema(mode="serialization")
        schema.pop("title")
        schema.pop("type")
        return schema

    def bind(self, parameter_values: ParameterValues) -> inspect.BoundArguments:
        """Given a set of parameter values, validates, processes, and creates a `BoundArguments` instance that can be
        used with `invoke`."""
        if parameter_values is None:
            parameter_values = {}

        bound = self.validate_argument_names(parameter_values)
        bound = self.validate_argument_types(bound)

        return bound

    def validate_argument_names(self, kwargs: Mapping[str, Any]) -> inspect.BoundArguments:
        """Lower-level helper for `bind()` that validates that the given parameters match the expected parameter
        names for this method."""

        # Signature.bind() is useful for two reasons: first, validates that args and kwargs are valid parameters for
        # our method- for example, keyword-only arguments must appear in kwargs. Second, it matches up the names for
        # both positional and named args with the given values, which gives us a nice dictionary to pass on to Pydantic.

        try:
            bound = self.signature.bind(**kwargs)
        except TypeError as err:
            raise InvalidParameterNameError(method=self.name, message=f"{err}") from err

        return bound

    def validate_argument_types(self, bound: inspect.BoundArguments) -> inspect.BoundArguments:
        """Lower-level helper for `bind()` that validates the types of the parameters against the declared types
        for this method.

        This is where plain JSON values are deserialized by Pydantic into reified function arguments.
        """

        # BaseModel.validate() does actual *type* validation on the passed arguments. Signature verifies the *shape*,
        # this verifies the *value*.
        try:
            validated = self.model.model_validate(bound.arguments)
        except pydantic.ValidationError as err:
            raise InvalidParameterValueError(method=self.name, message=f"{err}") from err

        # Since Pydantic will do type coercion, the values in bound need to be updated with the possibly coerced values.
        for k in validated.model_fields_set:
            bound.arguments[k] = getattr(validated, k)

        return bound


def is_async(fn) -> bool:
    return inspect.iscoroutinefunction(fn)


class SyncMethod(BaseMethod[SyncMethodFn]):
    @classmethod
    @override
    def create(cls, fn: SyncMethodFn, *, name: str | None = None) -> SyncMethod:
        if is_async(fn):
            msg = f"Cannot use async function {fn.__qualname__} for SyncMethod"
            raise InvalidSyncAsyncMethodError(msg)

        return super().create(fn=fn, name=name)

    def invoke(self, bound: inspect.BoundArguments) -> MethodFnReturn:
        return self.fn(*bound.args, **bound.kwargs)


class AsyncMethod(BaseMethod[AsyncMethodFn]):
    @classmethod
    @override
    def create(cls, fn: AsyncMethodFn, *, name: str | None = None) -> AsyncMethod:
        if not is_async(fn):
            msg = f"Cannot use sync function {fn.__qualname__} for AsyncMethod"
            raise InvalidSyncAsyncMethodError(msg)

        return super().create(fn=fn, name=name)

    async def invoke(self, bound: inspect.BoundArguments) -> MethodFnReturn:
        return await self.fn(*bound.args, **bound.kwargs)


def model_from_signature(name: str, fn: MethodFn, signature: inspect.Signature) -> type[pydantic.BaseModel]:
    validate_parameter_binding(name, fn, signature)

    fields = {}

    # Note: this is actually the best way to check, since types.LambdaType is the same as types.FunctionType
    is_lambda = fn.__name__ == "<lambda>"

    for param_name, param in signature.parameters.items():
        annotation = param.annotation

        if is_lambda:
            annotation = Any

        if annotation == param.empty:
            raise MissingParameterAnnotationError(function_name=fn.__qualname__, parameter_name=param_name)

        default = param.default if param.default is not param.empty else ...
        fields[param_name] = (annotation, default)

    try:
        model = pydantic.create_model(
            name,
            __config__=None,
            __doc__=None,
            __base__=None,
            __module__=fn.__module__,
            __validators__=None,
            __cls_kwargs__=None,
            **fields,
        )
    except pydantic.PydanticUserError as err:
        raise InvalidValidationModelError(fn=fn, message=f"{err}") from err

    return model


def validate_parameter_binding(name: str, fn: MethodFn, signature: inspect.Signature):
    """Checks if a function has any positional-only arguments.

    This is needed because our RPC messages expect to pass parameters by name (keyword arguments), but Python allows
    a function to have a mix of binding types, and it's not possible for us to pass positional-only parameters by name.
    """

    for p in signature.parameters.values():
        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.VAR_POSITIONAL):
            raise InvalidParameterBindingError(name=name)
