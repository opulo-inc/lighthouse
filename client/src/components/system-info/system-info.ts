/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { hostStore } from "@glimmer/stores/host";
import styles from "./system-info.styles";

import { useSelector } from "@glimmer/common/yrsa";
import "../debug";

@element
export class GlSystemInfo extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _systemInfo = useSelector(
        this,
        hostStore.select(({ systemInfo }) => systemInfo),
    );

    override render() {
        const systemInfo = this._systemInfo.get();

        if (systemInfo) {
            return html`<gl-debug-show-object .object=${systemInfo}></gl-debug-show-object>`;
        } else {
            return html`System info not available`;
        }
    }
}
