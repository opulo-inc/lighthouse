/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import { customElement } from "lit/decorators.js";
import { GlimmerStateController } from "../../controllers/glimmer-state";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import "../debug/debug-show-object";
import styles from "./system-info.styles";

@customElement("gl-system-info")
export class GlSystemInfo extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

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
