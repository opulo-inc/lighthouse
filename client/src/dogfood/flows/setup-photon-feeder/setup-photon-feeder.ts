/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isNumber } from "@glimmer/common/types";
import { computed, watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { DetailsListBuilder, styles as detailsListStyles } from "@glimmer/dogfood/components/detail-list-builder";
import "@glimmer/dogfood/components/host-error";
import type { ConfigUpdates } from "@glimmer/dogfood/feeders/photon/schema";
import {
    actions as photonActions,
    store as photonStore,
    type PhotonFeeder,
} from "@glimmer/dogfood/feeders/photon/store";
import { store as jobStore, type Part } from "@glimmer/dogfood/job/store";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import "@glimmer/dogfood/wizards/components/jogger";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import { css, element, html, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import type { Flow } from "./schema";
import { actions, isBusy, store } from "./store";

const currentFeeder = computed([store.leaves.feeder_name(), photonStore.leaves.feeders()], ([feeder_name, feeders]) => {
    console.log("current feeder updated", feeders);
    const feeder = feeders[feeder_name];
    return feeder;
});

const dl = new DetailsListBuilder();

@element
export class DfSetupPhotonFeeder extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        detailsListStyles,
        css`
            [part="form-container"] {
                max-width: var(--size-container-5);
                margin-inline: auto;
            }
        `,
    ];

    @watch(store.leaves.state)
    accessor _state!: Flow["state"];

    @watch(store.leaves.feeder_name)
    accessor _name!: string;

    @watch(isBusy)
    accessor _isBusy!: boolean;

    @watch(currentFeeder)
    accessor _currentFeeder!: PhotonFeeder | undefined;

    @watch(jobStore.leaves.parts)
    accessor _parts!: Part[];

    private _buttons = defineButtons(
        {
            confirmAddress: {
                label: "Continue",
                action: actions.confirmAddress,
            },
            confirmConfig: {
                label: "Confirm",
                action: actions.confirmConfig,
            },
            restart: {
                label: "Restart",
                action: actions.start,
                variant: "secondary",
            },
            finish: {
                label: "Finish",
                action: actions.confirm,
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    protected override render() {
        const { _state, _name, _currentFeeder, _buttons, _parts } = this;

        if (!_currentFeeder) {
            return html`<p>expected feeder ${_name}, none found</p>`;
        }

        const {
            address,
            validation_errors,
            is_present,
            presence_result,
            part,
            rotation_in_tape,
            feed_distance_mm,
            position,
            rotation,
            nozzle,
            initial_part_rotation,
            is_configured,
        } = _currentFeeder;

        let presenceMessage = is_present ? "Present" : "Not present";
        if (!is_present && presence_result?.error) {
            presenceMessage += `: ${presence_result.error.string ?? "unknown error"}`;
        }
        const addressMessage = validation_errors?.["address"];
        const partMessage = validation_errors?.["part"];

        const joggerPart = html`<df-jogger-xyz
            .position=${position}
            .adjustPosition=${actions.move}
            name="pick position">
            <gl-stack slot="extras" spacing="3" class="long-buttons">
                <gl-button quiet hidden> Reset to floor position </gl-button>
            </gl-stack>
        </df-jogger-xyz>`;

        const parts = {
            initial: nothing,
            set_address: html`
                <form part="form-container" @submit=${this.handleUpdateAddress}>
                    <gl-stack spacing="l">
                        <gl-field label="Address / slot" validation-message=${addressMessage ?? ""}>
                            <gl-text-input
                                type="number"
                                step="1"
                                min="1"
                                max="100"
                                name="address"
                                autocomplete="off"
                                value=${address ?? ""}></gl-text-input>
                        </gl-field>
                        <gl-field label="Status">
                            <gl-text-input type="text" value=${presenceMessage ?? ""} readonly inert></gl-text-input>
                            <gl-button variant="primary" type="submit"> Check </gl-button>
                        </gl-field>
                        <p>Note: continuing will cause the machine to move to the feeder's position.</p>
                    </gl-stack>
                </form>
                ${_buttons.confirmAddress(validation_errors?.["address"] == null)}
            `,
            set_config: html` <gl-stack horizontal>
                    ${joggerPart}
                    <gl-panel>
                        <form @submit=${this.handleUpdateConfig} @change=${this.handleUpdateConfig}>
                            <gl-stack spacing="l">
                                <gl-field label="Part" validation-message=${partMessage ?? ""}>
                                    <gl-combobox name="part" autocomplete="off" value=${part ?? ""}>
                                        <gl-menu-item>None</gl-menu-item>
                                        ${_parts.map(
                                            (part) =>
                                                html`<gl-menu-item value=${part.name}>${part.name}</gl-menu-item>`,
                                        )}
                                    </gl-combobox>
                                </gl-field>
                                <gl-field label="Nozzle" validation-message=${validation_errors?.["nozzle"]}>
                                    <gl-combobox name="nozzle" value=${nozzle ?? ""}>
                                        <gl-menu-item value="left">Left</gl-menu-item>
                                        <gl-menu-item value="right">Right</gl-menu-item>
                                    </gl-combobox>
                                </gl-field>
                                <gl-field
                                    label="Part rotation in tape"
                                    validation-message=${validation_errors?.["rotation_in_tape"]}>
                                    <gl-text-input
                                        type="number"
                                        name="rotation_in_tape"
                                        value=${Formatters.degrees(rotation_in_tape)}
                                        suffix="°"></gl-text-input>
                                </gl-field>
                                <gl-field
                                    label="Feed distance"
                                    validation-message=${validation_errors?.["feed_distance_mm"]}>
                                    <gl-text-input
                                        type="number"
                                        name="feed_distance_mm"
                                        value=${Formatters.mm(feed_distance_mm)}
                                        suffix="mm">
                                    </gl-text-input>
                                    <gl-button @--button-click=${this.handleFeed} ?disabled=${!is_configured}>
                                        Feed
                                    </gl-button>
                                </gl-field>
                                <gl-field
                                    label="Feeder rotation"
                                    validation-message=${validation_errors?.["rotation"]}
                                    caption="Front feeders are typically 0°, rear feeders are typically 180°">
                                    <gl-text-input
                                        type="number"
                                        name="rotation"
                                        value=${Formatters.degrees(rotation)}
                                        suffix="°"></gl-text-input>
                                </gl-field>
                            </gl-stack>
                        </form>
                    </gl-panel>
                </gl-stack>
                ${_buttons.restart()} ${_buttons.confirmConfig(!!is_configured)}`,
            review: [
                dl.list(
                    dl.field("Name", dl.text(_name)),
                    dl.field("Address / slot", dl.text(address)),
                    dl.field("Position & rotation", dl.xyzr(position, rotation)),
                    dl.field("Part", dl.text(part)),
                    dl.field("Nozzle", dl.text(nozzle)),
                    dl.field("Feed distance", dl.mm(feed_distance_mm)),
                    dl.field("Part rotation in tape", dl.degrees(rotation)),
                    dl.field("Initial part rotation", dl.degrees(initial_part_rotation)),
                ),
                _buttons.restart(),
                _buttons.finish(),
            ],
            done: html`done`,
        }[_state];

        return html`<df-step-layout label="Setup photon feeder : ${_name}">
            ${parts} ${_buttons.cancelAndBusy()}
        </df-step-layout>`;
    }

    async handleUpdateAddress(e: SubmitEvent) {
        e.preventDefault();
        const form = e.target as HTMLFormElement;

        if (!form.checkValidity) {
            return;
        }

        const data = getFormData(form);
        const address = data["address"];

        if (!isNumber(address)) {
            return;
        }

        await actions.updateAddress(address);
    }

    async handleUpdateConfig(e: SubmitEvent | Event) {
        e.preventDefault();
        const form = (e.target as HTMLElement).closest("form");

        if (!form) {
            return;
        }

        if (!form.checkValidity) {
            return;
        }

        const data = getFormData(form) as unknown as ConfigUpdates;

        await photonActions.setConfig(this._name, data);
    }

    async handleFeed(e: ButtonClickEvent) {
        e.preventDefault();

        // TODO: Handle error here?
        await photonActions.feed(this._name, true);
    }
}
