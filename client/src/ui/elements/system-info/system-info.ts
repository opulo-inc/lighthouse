/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import { GlimmerStateController } from "../../controllers/glimmer-state";
import "../../internals/shoelace";
import baseStyles from "../../styles/base";
import "../debug/debug-show-object";

@customElement("gl-system-info")
export class GlSystemInfo extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                height: 100%;
                display: flex;
                flex-direction: column;
            }
        `,
    ];

    private _glimmerState = new GlimmerStateController(this, "systemInfo");

    override render() {
        const sysinfo = this._glimmerState.value.systemInfo;

        if (sysinfo) {
            return html`<gl-debug-show-object .object=${sysinfo}></gl-debug-show-object>`;
        } else {
            return html`System info not available`;
        }
    }
}
