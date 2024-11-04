/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { asArray } from "@glimmer/common/array";
import { isArray, isObject, isPrimitive, isSet } from "@glimmer/common/types";
import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html, type PropertyValueMap, type TemplateResult } from "@glimmer/lit";
import styles from "./debug-show-object.styles";

/**
 * Generic element that displays a JavaScript value in a nice table/list.
 *
 * Example:
 *
 *  <gl-debug-show-object .object=${thing}></gl-debug-show-object>
 */
@element
export class GlDebugShowObject extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @dotProperty()
    public object: unknown;

    override render() {
        const renderObj = (o: unknown, depth: number = 0) => {
            if (depth > 10) {
                return html`<span class="other">Depth exceeded!</span>`;
            }
            if (o === null) {
                return html`<span class="null">null</span>`;
            }
            if (o === undefined) {
                return html`<span class="null">undefined</span>`;
            }
            if (isPrimitive(o)) {
                return html`<span class="primitive">${o}</span>`;
            }
            if (isArray(o) || isSet(o)) {
                const entries: TemplateResult[] = asArray(o).map((v) => {
                    return html`<gl-list-item>${renderObj(v, depth + 1)}</gl-list-item>`;
                });
                return html`<gl-list striped hoverable spacing="2" class="array">${entries}</gl-list>`;
            }
            if (isObject(o)) {
                const entries: TemplateResult[] = Object.entries(o).map(([k, v]) => {
                    return html`<gl-list-item>
                        <span class="key">${k}</span>
                        <span class="value">${renderObj(v, depth + 1)}</span>
                    </gl-list-item>`;
                });
                return html`<gl-list spacing="2" striped hoverable class="object"> ${entries} </gl-list>`;
            }
            return html`<span class="other">${o}</span>`;
        };

        return renderObj(this.object);
    }

    protected override shouldUpdate(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): boolean {
        return true;
    }
}
