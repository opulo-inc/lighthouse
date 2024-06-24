/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, useStore } from "@glimmer/lit";
import { hostStore } from "@glimmer/stores";
import styles from "./system-info.styles";

import "../debug";

@element
export class GlSystemInfo extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    private _host = hostStore;

    override render() {
        const { system_info } = this._host.state ?? {};

        if (system_info) {
            return html`<gl-debug-show-object .object=${system_info}></gl-debug-show-object>`;
        } else {
            return html`System info not available`;
        }
    }
}
