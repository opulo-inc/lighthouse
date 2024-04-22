/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import { customElement } from "lit/decorators.js";
import type { SystemInfo } from "../../../core/rpc/host";
import { GlimmerElement } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../../internals/shoelace";
import "../debug/debug-show-object";
import styles from "./system-info.styles";

@customElement("gl-system-info")
export class GlSystemInfo extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @glimmerState("systemInfo")
    private _systemInfo?: SystemInfo;

    override render() {
        if (this._systemInfo) {
            return html`<gl-debug-show-object .object=${this._systemInfo}></gl-debug-show-object>`;
        } else {
            return html`System info not available`;
        }
    }
}
