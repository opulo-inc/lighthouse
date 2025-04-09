# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Numpy helpers."""

from typing import Literal

import numpy as np

L = Literal

type S_XD = tuple[int, ...]
type S_1D = tuple[int]
type S_2D = tuple[int, int]
type S_3D = tuple[int, int, int]
type S_ND[Dim] = tuple[int, Dim]

type F64 = np.dtype[np.float64]
type F32 = np.dtype[np.float32]
type I64 = np.dtype[np.int64]
type I32 = np.dtype[np.int32]
type U64 = np.dtype[np.uint64]
type U32 = np.dtype[np.uint32]
type U8 = np.dtype[np.uint8]
type BOOL = np.dtype[np.bool_]

type Float64Array = np.ndarray[S_XD, F64]
type Float64ArrayND[S: S_XD] = np.ndarray[S, F64]
type Float64Array1D = np.ndarray[S_1D, F64]
type Float64Array2D = np.ndarray[S_2D, F64]
type Float64Array3D = np.ndarray[S_3D, F64]
type Float64x2Array = np.ndarray[tuple[int, L[2]], F64]
type Float64x3Array = np.ndarray[tuple[int, L[3]], F64]
type Float64x4Array = np.ndarray[tuple[int, L[4]], F64]

type Float32Array = np.ndarray[S_XD, F32]
type Float32ArrayND[S: S_XD] = np.ndarray[S, F32]
type Float32Array1D = np.ndarray[S_1D, F32]
type Float32Array2D = np.ndarray[S_2D, F32]
type Float32Array3D = np.ndarray[S_3D, F32]
type Float32x2Array = np.ndarray[tuple[int, L[2]], F32]
type Float32x3Array = np.ndarray[tuple[int, L[3]], F32]
type Float32x4Array = np.ndarray[tuple[int, L[4]], F32]

type Int64Array = np.ndarray[S_XD, I64]
type Int64ArrayND[S: S_XD] = np.ndarray[S, I64]
type Int64Array1D = np.ndarray[S_1D, I64]
type Int64Array2D = np.ndarray[S_2D, I64]
type Int64Array3D = np.ndarray[S_3D, I64]
type Int64x2Array = np.ndarray[tuple[int, L[2]], I64]
type Int64x3Array = np.ndarray[tuple[int, L[3]], I64]
type Int64x4Array = np.ndarray[tuple[int, L[4]], I64]

type Int32Array = np.ndarray[S_XD, I32]
type Int32ArrayND[S: S_XD] = np.ndarray[S, I32]
type Int32Array1D = np.ndarray[S_1D, I32]
type Int32Array2D = np.ndarray[S_2D, I32]
type Int32Array3D = np.ndarray[S_3D, I32]
type Int32x2Array = np.ndarray[tuple[int, L[2]], I32]
type Int32x3Array = np.ndarray[tuple[int, L[3]], I32]
type Int32x4Array = np.ndarray[tuple[int, L[4]], I32]

type UInt64Array = np.ndarray[S_XD, U64]
type UInt64ArrayND[S: S_XD] = np.ndarray[S, U64]
type UInt64Array1D = np.ndarray[S_1D, U64]
type UInt64Array2D = np.ndarray[S_2D, U64]
type UInt64Array3D = np.ndarray[S_3D, U64]
type Uint64x2Array = np.ndarray[tuple[int, L[2]], U64]
type Uint64x3Array = np.ndarray[tuple[int, L[3]], U64]
type Uint64x4Array = np.ndarray[tuple[int, L[4]], U64]

type Uint32Array = np.ndarray[S_XD, U32]
type Uint32ArrayND[S: S_XD] = np.ndarray[S, U32]
type Uint32Array1D = np.ndarray[S_1D, U32]
type Uint32Array2D = np.ndarray[S_2D, U32]
type Uint32Array3D = np.ndarray[S_3D, U32]
type Uint32x2Array = np.ndarray[tuple[int, L[2]], U32]
type Uint32x3Array = np.ndarray[tuple[int, L[3]], U32]
type Uint32x4Array = np.ndarray[tuple[int, L[4]], U32]

type Uint8Array = np.ndarray[S_XD, U8]
type Uint8ArrayND[S: S_XD] = np.ndarray[S, U8]
type Uint8Array1D = np.ndarray[S_1D, U8]
type Uint8Array2D = np.ndarray[S_2D, U8]
type Uint8Array3D = np.ndarray[S_3D, U8]
type Uint8x2Array = np.ndarray[tuple[int, L[2]], U8]
type Uint8x3Array = np.ndarray[tuple[int, L[3]], U8]
type Uint8x4Array = np.ndarray[tuple[int, L[4]], U8]

type BoolArray = np.ndarray[S_XD, BOOL]
type BoolArrayND[S: S_XD] = np.ndarray[S, BOOL]
type BoolArray1D = np.ndarray[S_1D, BOOL]
type BoolArray2D = np.ndarray[S_2D, BOOL]
type BoolArray3D = np.ndarray[S_3D, BOOL]
