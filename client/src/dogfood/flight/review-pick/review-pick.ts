/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/preflight/components/jogger";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html } from "@glimmer/lit";

import Formatters from "@glimmer/dogfood/common/formatters";
import type { ButtonClickEvent, GlSwitch } from "@glimmer/elements";
import styles from "./review-pick.styles";
import { store } from "./store";

@element
export class DfReviewPick extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private placement = useSelector(
        this,
        store.select(({ placement }) => placement),
    );
    private jogger = useSelector(
        this,
        store.select(({ jogger }) => jogger),
    );
    private isVacuumEnabled = useSelector(
        this,
        store.select(({ is_vacuum_enabled: vacuum_enabled }) => vacuum_enabled),
    );

    override render() {
        const { board_name, name, part_name, nozzle, feeder_name, pick_xyz } = this.placement.get();
        const jogger = this.jogger.get();
        const isVacuumEnabled = this.isVacuumEnabled.get();

        return html`<gl-panel title="Review pick" icon="colorize">
            <gl-stack>
                <gl-center>
                    <df-jogger-xyz
                        .jogger=${jogger}
                        .adjustPosition=${store.get().adjustPosition}
                        name="${nozzle} nozzle">
                        <gl-stack slot="extras" horizontal justify-content="space-between">
                            <gl-field label="Vacuum" @change=${this._handleVacuumChange}>
                                <gl-switch name="vacuum" ?checked=${isVacuumEnabled}></gl-switch>
                            </gl-field>
                            <gl-button name="move_to_pick" @--button-click=${this._handleActionClick}>
                                Move to pick location
                            </gl-button>
                        </gl-stack>
                    </df-jogger-xyz>
                </gl-center>
                <gl-field label="Board">
                    <gl-text-input readonly value="${board_name}"></gl-text-input>
                </gl-field>
                <gl-field label="Placement">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="Part">
                    <gl-text-input readonly value="${part_name}"></gl-text-input>
                </gl-field>
                <gl-field label="Nozzle">
                    <gl-text-input readonly value="${nozzle}"></gl-text-input>
                </gl-field>
                <gl-field label="Feeder">
                    <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                </gl-field>
                <gl-field label="Pick location">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value=${Formatters.mm(pick_xyz?.[0])}></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value=${Formatters.mm(pick_xyz?.[1])}></gl-text-input>
                    <label for="z">Z</label>
                    <gl-text-input name="z" readonly value=${Formatters.mm(pick_xyz?.[2])}></gl-text-input>
                </gl-field>
            </gl-stack>
            <gl-stack slot="footer" @--button-click=${this._handleActionClick}>
                <gl-stack horizontal justify-content="space-between">
                    <gl-button-group>
                        <gl-button name="discard" variant="secondary" quiet>Discard</gl-button>
                    </gl-button-group>
                    <gl-button-group align="right">
                        <gl-button name="retry_feed">Retry feed</gl-button>
                        <gl-button name="retry_pick">Retry pick</gl-button>
                        <gl-button name="save_and_continue" variant="accent" ?disabled=${!jogger.was_moved}>
                            Save & continue
                        </gl-button>
                    </gl-button-group>
                </gl-stack>
                <gl-stack horizontal justify-content="space-between">
                    <gl-button name="cancel" variant="danger" quiet>Cancel</gl-button>
                    <gl-button name="continue" variant="success">Continue</gl-button>
                </gl-stack>
            </gl-stack>
        </gl-panel>`;
    }

    private async _handleActionClick({ source: { name } }: ButtonClickEvent) {
        switch (name) {
            case "cancel":
                return await store.get().cancelPlacement();
            case "continue":
                return await store.get().resume();
            case "discard":
                return await store.get().discard();
            case "retry_feed":
                return await store.get().retryFeedAndPick();
            case "retry_pick":
                return await store.get().retryPick();
            case "save_and_continue":
                return await store.get().confirmPick();
            case "move_to_pick":
                return await store.get().moveToPickLocation();
        }
    }

    private async _handleVacuumChange({ target }: InputEvent) {
        const checked = (target as GlSwitch).checked;
        if (checked) {
            return await store.get().enableVacuum();
        } else {
            return await store.get().disableVacuum();
        }
    }
}
