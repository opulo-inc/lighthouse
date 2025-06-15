/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { AsyncDirective, directive, nothing, type ElementPart } from "./aliases";

type PropMap = Record<string, unknown>;

/**
 * Similar to styleMap and classMap, this applies a map of properties to the element.
 *
 * This is based on Spectrum's `SpreadPropsDirective` and OpenWC's `spreadProps`.
 *
 * Refs:
 * - https://github.com/open-wc/open-wc/blob/master/packages/lit-helpers/src/spread.ts
 * - https://github.com/adobe/spectrum-web-components/blob/main/test/lit-helpers.ts
 * - https://github.com/lit/lit/pull/1960
 */
class SpreadPropsDirective extends AsyncDirective {
    host!: object;
    element!: Element;
    prevData: PropMap = {};

    render(_spreadData: PropMap) {
        return nothing;
    }

    override update(part: ElementPart, [spreadData]: Parameters<this["render"]>) {
        if (this.element !== part.element) {
            this.element = part.element;
        }
        this.host = part.options?.host || this.element;
        this.apply(spreadData);
        this.groom(spreadData);
        this.prevData = { ...spreadData };
    }

    apply(data: PropMap) {
        if (!data) return;
        const { prevData, element } = this;

        for (const [key, value] of Object.entries(data)) {
            if (value === prevData[key]) {
                continue;
            }
            (element as Record<string, any>)[key] = value;
        }
    }

    groom(data: PropMap) {
        const { prevData, element } = this;
        if (!prevData) return;

        const elementAsRecord = element as Record<string, any>;

        for (const [key, prevValue] of Object.entries(prevData)) {
            if (!data || (!(key in data) && elementAsRecord[key] === prevValue)) {
                elementAsRecord[key] = undefined;
            }
        }
    }
}

export const spreadProps = directive(SpreadPropsDirective);
