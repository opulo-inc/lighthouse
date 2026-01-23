# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import inspect
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Self, override

import pydantic

from .errors import (
    ConflictingParameterBindingError,
    InvalidParameterNameError,
    InvalidParameterStructureError,
    InvalidParameterValueError,
    InvalidSyncAsyncMethodError,
    InvalidValidationModelError,
    MissingParameterAnnotationError,
)
from .messages import ParameterValues, Response, Result

type MethodFnReturn = Response | Result
type AsyncMethodFn = Callable[..., Awaitable[MethodFnReturn]]
type SyncMethodFn = Callable[..., MethodFnReturn]
type MethodFn = AsyncMethodFn | SyncMethodFn
type JSONSchema = dict[str, Any]
type Method = AsyncMethod | SyncMethod


@dataclass(slots=True, frozen=True)
class BaseMethod[M: SyncMethodFn | AsyncMethodFn]:
    name: str
    fn: M
    binding: ParameterBinding = field(repr=False)
    signature: inspect.Signature = field(repr=False)
    model: type[pydantic.BaseModel] = field(repr=False)

    @classmethod
    def create(cls, fn: M, *, name: str | None = None) -> Self:
        if name is None:
            name = fn.__name__

        signature = inspect.signature(fn, follow_wrapped=True, eval_str=True)
        binding = determine_parameter_binding(fn, signature)
        model = model_from_signature(
            name=name,
            fn=fn,
            signature=signature,
        )

        return cls(
            fn=fn,
            name=name,
            binding=binding,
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
        args, kwargs = self.validate_argument_binding(parameter_values)
        bound = self.validate_argument_names(args, kwargs)
        bound = self.validate_argument_types(bound)
        return bound

    def validate_argument_binding(self, parameter_values: ParameterValues) -> tuple[Sequence[Any], Mapping[str, Any]]:
        """Lower-level helper for `bind()` that validates that the given parameter values match the binding style used
        by this method."""

        args_type_name = type(parameter_values).__qualname__

        args: Sequence[Any] | None = ()
        kwargs: Mapping[str, Any] | None = {}

        match self.binding:
            case ParameterBinding.BY_POSITION:
                match parameter_values:
                    case Mapping():
                        raise InvalidParameterStructureError(
                            method=self.name, expected="array (sequence)", actual=args_type_name
                        )
                    case Sequence():
                        args = parameter_values
                    case None:
                        pass
            case ParameterBinding.BY_NAME:
                match parameter_values:
                    case Mapping():
                        kwargs = parameter_values
                    case Sequence():
                        raise InvalidParameterStructureError(
                            method=self.name, expected="object (mapping)", actual=args_type_name
                        )
                    case None:
                        pass
            case ParameterBinding.BY_EITHER:
                match parameter_values:
                    case Mapping():
                        kwargs = parameter_values
                    case Sequence():
                        args = parameter_values
                    case None:
                        pass

        return args, kwargs

    def validate_argument_names(self, args: Sequence[Any], kwargs: Mapping[str, Any]) -> inspect.BoundArguments:
        """Lower-level helper for `bind()` that validates that the given parameters match the expected parameter
        names for this method."""

        # Signature.bind() is useful for two reasons: first, validates that args and kwargs are valid parameters for
        # our method- for example, keyword-only arguments must appear in kwargs. Second, it matches up the names for
        # both positional and named args with the given values, which gives us a nice dictionary to pass on to Pydantic.

        try:
            bound = self.signature.bind(*args, **kwargs)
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


class ParameterBinding(enum.StrEnum):
    BY_POSITION = enum.auto()
    BY_NAME = enum.auto()
    BY_EITHER = enum.auto()


def determine_parameter_binding(fn: MethodFn, signature: inspect.Signature) -> ParameterBinding:
    """Determines the function's parameter binding:

    - If the function has only positional parameters, it's `BY_POSITION`.
    - If the function has only named parameters, it's `BY_NAME`.
    - If the function does specify any named-only or positional-only parameters, it's `BY_EITHER`.
    - If the function has a mix of named-only, positional-only, and positional or named parameters,
      then `InvalidMethodError` is raised.

    This is needed because JSON-RPC requires that `Request.params` is either an `Array` (for positional parameters) or
    an `Object` (for named parameters), whereas Python is a bit more loose.
    """
    has_pos_only = False
    has_kw_only = False

    for p in signature.parameters.values():
        if p.kind in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.VAR_KEYWORD):
            has_kw_only = True
        elif p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.VAR_POSITIONAL):
            has_pos_only = True

    if has_pos_only and has_kw_only:
        raise ConflictingParameterBindingError(name=fn.__qualname__)

    if has_kw_only:
        return ParameterBinding.BY_NAME
    if has_pos_only:
        return ParameterBinding.BY_POSITION

    return ParameterBinding.BY_EITHER


def model_from_signature(name: str, fn: MethodFn, signature: inspect.Signature) -> type[pydantic.BaseModel]:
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
