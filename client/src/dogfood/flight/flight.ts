/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import "../preflight/components/camera-preview";

import "./flight-layout";
import styles from "./flight.styles";
import "./placements-table";
import type { LastAction, NextAction } from "./schema";
import { store } from "./store";

@element
export class DfFlight extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @watch(store.leaves.last_action)
    accessor _lastAction!: LastAction | null;

    @watch(store.leaves.next_action)
    accessor _nextAction!: NextAction | null;

    override render() {
        const { _lastAction, _nextAction } = this;

        const camera = html`<df-camera-preview show-bottom show-vision></df-camera-preview>`;
        const lastAction = html`
            <gl-panel variant="secondary">
                <div slot="title">Last action</div>
                <p>${_lastAction?.description}</p>
            </gl-panel>
        `;
        const nextAction = html`
            <gl-panel variant="primary">
                <div slot="title">Next action</div>
                <p>${_nextAction?.description}</p>
            </gl-panel>
        `;
        const controls = html`
            <gl-panel>
                <div slot="title">Controls</div>
                <gl-button>Resume</gl-button>
            </gl-panel>
        `;

        return html`
            <df-flight-layout>
                <gl-stack horizontal part="header">
                    ${camera}
                    <gl-stack> ${lastAction} ${nextAction} </gl-stack>
                    ${controls}
                </gl-stack>
                <df-flight-placements-table></df-flight-placements-table>
            </df-flight-layout>
        `;
    }
}
