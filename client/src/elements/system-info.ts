/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";
import { WithDisposable } from "../base/lit/disposable";
import { isPrimitive } from "../base/types";
import type { GlimmerState } from "../core/glimmer";
import { glimmer } from "../core/globals";
import "./shoelace";
import baseStyles from "./styles";

@customElement("gl-system-info")
export class GlSystemInfo extends WithDisposable(LitElement) {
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

    @property({ attribute: false })
    private _systemInfo: GlimmerState["system_info"] = {};

    override connectedCallback(): void {
        super.connectedCallback();

        this._systemInfo = glimmer.state.system_info;

        this.addDisposable(
            glimmer.onStateChange((state) => {
                this._systemInfo = state.system_info;
            }),
        );
    }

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

        return renderObj(this._systemInfo);
    }
}
