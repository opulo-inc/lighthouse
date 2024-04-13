/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html, type TemplateResult } from "lit";
import { customElement, property } from "lit/decorators.js";
import { isArray, isObject, isPrimitive, isSet } from "../base/types";
import "./shoelace";
import baseStyles from "./styles/base";
import { asArray } from "../base/array";

/**
 * Generic element that displays a JavaScript value in a nice table/list.
 *
 * Example:
 *
 *  <gl-debug-show-object .object=${thing}></gl-debug-show-object>
 */
@customElement("gl-debug-show-object")
export class GlDebugShowObject extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: flex;
                flex-direction: column;
                font-family: var(--sl-font-sans);
                font-size: var(--sl-font-size-small);
                font-weight: var(--sl-font-weight-normal);
                line-height: var(--sl-line-height-normal);
            }

            ul,
            li {
                all: unset;
                box-sizing: inherit;
                font: inherit;
            }

            ul {
                background-color: var(--sl-color-neutral-50);
                display: grid;
                grid-template-columns: min-content auto;
                grid-template-rows: min-content;
            }

            li {
                display: contents;
            }

            li:nth-child(even) span {
                background-color: var(--sl-color-neutral-100);
            }

            li span {
                display: block;
                padding: var(--sl-spacing-x-small);
            }

            span.key {
                font-weight: bold;
            }

            span.value:has(ul) {
                padding-inline: 0;
                padding-block: 0;
            }
        `,
    ];

    @property({ attribute: false })
    public object: unknown | null | undefined;

    override render() {
        const renderObj = (o: unknown | null | undefined) => {
            if (o === null) {
                return html`null`;
            }
            if (o === undefined) {
                return html`undefined`;
            }
            if (isPrimitive(o)) {
                return html`${o}`;
            }
            if (isArray(o) || isSet(o)) {
                const entries: TemplateResult[] = asArray(o).map((v) => {
                    return html`<li>${renderObj(v)}</li>`;
                });
                return html`<ul class="array">
                    ${entries}
                </ul>`;
            }
            if (isObject(o)) {
                const entries: TemplateResult[] = Object.entries(o).map(
                    ([k, v]) => {
                        return html`<li>
                            <span class="key">${k}</span
                            ><span class="value">${renderObj(v)}</span>
                        </li>`;
                    },
                );
                return html`<ul class="object">
                    ${entries}
                </ul>`;
            }
            return html`${o}`;
        };

        console.log("rendering", this.object);

        return renderObj(this.object);
    }
}
