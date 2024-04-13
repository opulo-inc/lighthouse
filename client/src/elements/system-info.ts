/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import { isPrimitive } from "../base/types";
import "./shoelace";
import baseStyles from "./styles";
import { GlimmerStateController } from "./controllers/glimmer-state";

@customElement("gl-system-info")
export class GlSystemInfo extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                height: 100%;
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
                max-height: 100%;
                overflow-y: auto;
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
        `,
    ];

    private _glimmerState = new GlimmerStateController(this, "systemInfo");

    override render() {
        const renderObj = (o: object) => {
            return html`<ul>
                ${Object.entries(o).map(([k, v]) => {
                    if (!isPrimitive(v)) {
                        v = renderObj(v as object);
                    }
                    return html`<li><span>${k}</span><span>${v}</span></li>`;
                })}
            </ul>`;
        };

        const sysinfo = this._glimmerState.value.systemInfo;

        if (sysinfo) {
            return renderObj(sysinfo);
        } else {
            return html`System info not available`;
        }
    }
}
