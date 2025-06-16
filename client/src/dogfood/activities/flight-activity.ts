/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import { useSelector } from "@glimmer/common/yrsa";
import { dogfoodStore } from "../stores/dogfood";
import styles from "./default-activity.styles";

@element
export class GlDogfoodFlightActivity extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    private _state = useSelector(
        this,
        dogfoodStore.select(({ flight_progress }) => flight_progress),
    );

    override render() {
        const state = this._state.get();

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Flight</span>
                <gl-button slot="actions" variant="danger" icon="cancel" @click=${this._handleCancelClick}>
                    Cancel
                </gl-button>
            </gl-workbench-header>
            <main>
                <p>This is where I'd put the flight view, IF I HAD ONE.</p>
                <pre>${JSON.stringify(state)}</pre>
            </main>
        </gl-workbench-layout>`;
    }

    private _handleCancelClick() {
        // TODO
    }
}
