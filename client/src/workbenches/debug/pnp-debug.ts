/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { pnpStore, type PNPState } from "@glimmer/stores/pnp";

@element
export class GlPnpDebug extends GlimmerElement {
    // static override styles = [...GlimmerElement.styles, styles];

    private _state = useSelector<PNPState>(
        this,
        pnpStore.select((s) => s),
    );

    override render() {
        return html`<gl-debug-show-object .object=${this._state.get()}></gl-debug-show-object>`;
    }
}
