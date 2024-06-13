/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/shoelace";
import { element, html, useStore } from "@glimmer/lit";
import { hostStore, type HostState } from "@glimmer/stores";
import "../debug";
import styles from "./system-info.styles";

@element
export class GlSystemInfo extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(hostStore)
    private _host?: HostState;

    override render() {
        const { system_info } = this._host ?? {};

        if (system_info) {
            return html`<gl-debug-show-object .object=${system_info}></gl-debug-show-object>`;
        } else {
            return html`System info not available`;
        }
    }
}
