/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isFunction } from "@glimmer/common/types";
import {
    directive,
    Directive,
    isSingleExpression,
    noChange,
    nothing,
    PartType,
    setCommittedValue,
    type AttributePart,
    type DirectiveParameters,
    type PartInfo,
} from "./aliases";

class HoldDirective extends Directive {
    constructor(partInfo: PartInfo) {
        super(partInfo);
        if (
            !(
                partInfo.type === PartType.PROPERTY ||
                partInfo.type === PartType.ATTRIBUTE ||
                partInfo.type === PartType.BOOLEAN_ATTRIBUTE
            )
        ) {
            throw new Error("The `hold` directive is not allowed on child or event bindings");
        }
        if (!isSingleExpression(partInfo)) {
            throw new Error("`hold` bindings can only contain a single expression");
        }
    }

    render(value: unknown, predicate: (() => boolean) | boolean | null | undefined) {
        return value;
    }

    override update(part: AttributePart, [value, predicate]: DirectiveParameters<this>) {
        if (value === noChange || value === nothing) {
            return value;
        }

        if (isFunction(predicate)) {
            predicate = predicate();
        }

        if (predicate) {
            setCommittedValue(part);
            return value;
        }

        return noChange;
    }
}

/**
 * The hold directive behaves like a gated version of the `live` directive.
 *
 * - When the `predicate` is `true`, it behaves exactly like `live`- the value is immediately applied to the element,
 *   regardless of previous values.
 * - When the `predicate` is `false`, it does not allow lit to update the value on the element.
 *
 * This is useful for situations like a slider control that updates some value on the server, which in turn causes the
 * element to update. Hold can be used to prevent updates until outstanding requests to the server are done, preventing
 * the control from "glitching".
 *
 */
export const hold = directive(HoldDirective);
