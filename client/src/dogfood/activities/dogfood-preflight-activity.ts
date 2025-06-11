/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import { dogfoodStore } from "../stores/dogfood";
import styles from "./dogfood-preflight-activity.styles";

@element
export class GlDogfoodPreflightActivity extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`
            <gl-workbench-header>
                <span slot="title">Preflight</span>
                <gl-button slot="actions" variant="danger" icon="cancel" @click=${this._handleCancelClick}>
                    Cancel
                </gl-button>
            </gl-workbench-header></gl-tab-group
        >`;
    }

    private async _handleCancelClick() {
        await dogfoodStore.get().preflightCancel();
    }
}
