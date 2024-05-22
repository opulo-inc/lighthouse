/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { asArray } from "@glimmer/base/array";
import { customElement, html, property, type TemplateResult } from "@glimmer/base/lit";
import { isArray, isObject, isPrimitive, isSet } from "@glimmer/base/types";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/layout";
import "../../elements/shoelace";
import styles from "./debug-show-object.styles";

/**
 * Generic element that displays a JavaScript value in a nice table/list.
 *
 * Example:
 *
 *  <gl-debug-show-object .object=${thing}></gl-debug-show-object>
 */
@customElement("gl-debug-show-object")
export class GlDebugShowObject extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ attribute: false })
    public object: unknown;

    override render() {
        const renderObj = (o: unknown) => {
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
                    return html`<gl-list-item>${renderObj(v)}</gl-list-item>`;
                });
                return html`<gl-list striped hoverable spacing="2" class="array">${entries}</gl-list>`;
            }
            if (isObject(o)) {
                const entries: TemplateResult[] = Object.entries(o).map(([k, v]) => {
                    return html`<gl-list-item>
                        <span class="key">${k}</span>
                        <span class="value">${renderObj(v)}</span>
                    </gl-list-item>`;
                });
                return html`<gl-list spacing="2" striped hoverable class="object"> ${entries} </gl-list>`;
            }
            return html`<span class="other">${o}</span>`;
        };

        return renderObj(this.object);
    }
}
