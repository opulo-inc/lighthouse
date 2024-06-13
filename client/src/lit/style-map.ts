/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { dasherize } from "@glimmer/common/string";
import type { StyleInfo } from "./aliases";

/**
 * Like Lit's styleMap, but can be used on any element, specifically intended
 * for the host element.
 *
 * Does not attempt to be efficient about updates.
 */
export function applyStyleMap(target: HTMLElement, styleInfo: Readonly<StyleInfo>) {
    const { style } = target;
    for (const [prop, val] of Object.entries(styleInfo)) {
        const cssName = prop.startsWith("-") ? prop : dasherize(prop);

        if (prop == null || prop == undefined) {
            style.removeProperty(cssName);
        } else {
            style.setProperty(cssName, `${val}`);
        }
    }
}
