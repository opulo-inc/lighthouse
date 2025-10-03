/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isString } from "@glimmer/common/types";

export const Formatters = {
    mm: (value: ValueLike, digits: number = 2) => _coerce(value, (value) => value.toFixed(digits)),
    angle: (value: ValueLike, digits: number = 1) =>
        _coerce(value, (value) => (value / (Math.PI / 180)).toFixed(digits)),
    degrees: (value: ValueLike, digits: number = 1) => _coerce(value, (value) => value.toFixed(digits)),
} as const;

export default Formatters;

type ValueLike = number | string | null | undefined;

function _coerce(value: ValueLike, formatter: (value: number) => string, fallback: string = "") {
    if (value === null || value === undefined) {
        return fallback;
    }
    if (isString(value)) {
        value = parseFloat(value);
    }

    return formatter(value);
}
