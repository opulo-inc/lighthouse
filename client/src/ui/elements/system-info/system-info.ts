/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html } from "@glimmer/base/lit";
import type { SystemInfo } from "@glimmer/core";
import { GlimmerElement, glimmerState } from "@glimmer/ui/internals";
import "../debug";
import "../shoelace";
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
