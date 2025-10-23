/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/preflight/components/jogger";
import type { ButtonClickEvent, GlSwitch } from "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html } from "@glimmer/lit";

import "../components/flight-layout";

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
    private didAdjustPosition = useSelector(
        this,
        store.select(({ did_adjust_position }) => did_adjust_position),
    );

    override render() {
        const { board_name, name, part_name, nozzle, rotation_in_tape, feeder_name, pick_xyz } = this.placement.get();
        const jogger = this.jogger.get();
        const isVacuumEnabled = this.isVacuumEnabled.get();
        const didAdjustPosition = this.didAdjustPosition.get();

        const badgesPart = [
            didAdjustPosition
                ? html`<gl-badge variant="primary"> <gl-icon>joystick</gl-icon> Pick position modified </gl-badge>`
                : html`<gl-badge variant="success"> <gl-icon>check</gl-icon> Will be placed </gl-badge>`,
        ];

        const continueButtonsPart = didAdjustPosition
            ? html`<gl-button name="confirm" icon="colorize" variant="success"> Confirm </gl-button>`
            : html`<gl-button name="resume" icon="resume" variant="success"> Resume </gl-button>
                  <gl-button name="step" trailing-icon="step" variant="accent"> Step </gl-button>`;

        return html` <df-flight-layout>
            <gl-panel title="Review pick" icon="colorize">
                <gl-stack>
                    <gl-center> </gl-center>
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
                    <gl-field label="Rotation in tape">
                        <gl-text-input readonly value="${rotation_in_tape}"></gl-text-input>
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
            </gl-panel>

            <df-jogger-xyz .jogger=${jogger} .adjustPosition=${store.get().adjustPosition} name="${nozzle} nozzle">
                <gl-stack slot="extras" horizontal justify-content="space-between">
                    <gl-button name="discard" variant="danger" @--button-click=${this._handleActionClick}>
                        Discard
                    </gl-button>
                    <gl-field label="Vacuum" @change=${this._handleVacuumChange}>
                        <gl-switch name="vacuum" ?checked=${isVacuumEnabled}></gl-switch>
                    </gl-field>
                    <gl-button name="move_to_pick" @--button-click=${this._handleActionClick}>
                        Move to pick location
                    </gl-button>
                </gl-stack>
            </df-jogger-xyz>

            <gl-button slot="left" name="skip" variant="danger" quiet @--button-click=${this._handleActionClick}>
                Skip
            </gl-button>
            <gl-button slot="left" name="retry_feed" @--button-click=${this._handleActionClick}> Retry feed </gl-button>
            <gl-button slot="left" name="retry_pick" @--button-click=${this._handleActionClick}> Retry pick </gl-button>
            <gl-button-group
                slot="right"
                part="continue-buttons"
                align="right"
                @--button-click=${this._handleActionClick}>
                <gl-stack part="badges" horizontal spacing="3"> ${badgesPart} </gl-stack>
                ${continueButtonsPart}
            </gl-button-group>
        </df-flight-layout>`;
    }

    private async _handleActionClick({ source: { name } }: ButtonClickEvent) {
        switch (name) {
            case "skip":
                return await store.get().cancelPlacement();
            case "resume":
                return await store.get().resume();
            case "step":
                return await store.get().stepOut();
            case "discard":
                return await store.get().discard();
            case "move_to_pick":
                return await store.get().moveToPickLocation();
            case "retry_feed":
                return await store.get().retryFeedAndPick();
            case "retry_pick":
                return await store.get().retryPick();
            case "confirm":
                return await store.get().confirmPick();
        }
    }

    private async _handleVacuumChange({ target }: InputEvent) {
        const checked = (target as GlSwitch).checked;
        return await store.get().setVacuumEnabled(checked);
    }
}
