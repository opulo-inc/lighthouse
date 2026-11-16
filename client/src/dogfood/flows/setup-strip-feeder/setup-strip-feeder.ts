/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { computed, watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { DetailsListBuilder, styles as detailsListStyles } from "@glimmer/dogfood/components/detail-list-builder";
import "@glimmer/dogfood/components/host-error";
import type { ConfigUpdates } from "@glimmer/dogfood/feeders/strip/schema";
import { actions as stripActions, store as stripStore, type StripFeeder } from "@glimmer/dogfood/feeders/strip/store";
import { store as jobStore, type Part } from "@glimmer/dogfood/job/store";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import "@glimmer/dogfood/wizards/components/jogger";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import { css, element, html, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import { FieldDataHelpers, xyField } from "@glimmer/dogfood/settings/forms";
import type { Flow } from "./schema";
import { actions, isBusy, store } from "./store";

const currentFeeder = computed([store.leaves.feeder_name(), stripStore.leaves.feeders()], ([feeder_name, feeders]) => {
    const feeder = feeders[feeder_name];
    return feeder;
});

const dl = new DetailsListBuilder();

@element
export class DfSetupStripFeeder extends GlimmerElement {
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
    accessor _currentFeeder!: StripFeeder | undefined;

    @watch(jobStore.leaves.parts)
    accessor _parts!: Part[];

    private _buttons = defineButtons(
        {
            moveToInitial: {
                label: "Continue",
                action: actions.moveToInitial,
            },
            confirmXy: {
                label: "Confirm",
                action: actions.confirmXy,
            },
            confirmXyz: {
                label: "Confirm",
                action: actions.confirmXyz,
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
            return html`<p>expected feeder ${_name}, none found</p>
                <pre>${JSON.stringify(store.get())}</pre>`;
        }

        const {
            name,
            validation_errors,
            part,
            rotation_in_tape,
            position,
            rotation,
            nozzle,
            is_configured,
            mode,
            step_distance,
            major_step_distance,
            stride,
            count,
            total,
        } = _currentFeeder;

        const positionXy: [number, number] | null = position != null ? [position[0], position[1]] : null;

        const partMessage = validation_errors?.["part"];

        const parts = {
            initial: nothing,
            started: html`
                <gl-stack spacing="l">
                    <p>Ready to check <code>${name}</code>, click continue to move to the initial feed position.</p>
                </gl-stack>
                ${_buttons.moveToInitial()}
            `,
            set_xy: html`<df-cameras slot="camera" show-top></df-cameras>
                <gl-center>
                    <df-jogger-xy .position=${positionXy} .adjustPosition=${actions.moveXy} name="pick position">
                    </df-jogger-xy>
                </gl-center>
                ${_buttons.confirmXy()}`,
            set_xyz: html`<gl-center>
                    <df-jogger-xyz .position=${position} .adjustPosition=${actions.moveXyz} name="pick position">
                    </df-jogger-xyz>
                </gl-center>
                ${_buttons.confirmXyz()}`,
            set_config: html` <gl-center>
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
                                    label="Feeder rotation"
                                    validation-message=${validation_errors?.["rotation"]}
                                    caption="Typically 0°">
                                    <gl-text-input
                                        type="number"
                                        name="rotation"
                                        value=${Formatters.degrees(rotation)}
                                        suffix="°"></gl-text-input>
                                </gl-field>
                                <gl-field
                                    label="Mode"
                                    validation-message=${validation_errors?.["mode"]}
                                    caption="Strip mode feeds in a straight line, tray mode feeds in a grid pattern">
                                    <gl-combobox name="mode" value=${mode ?? "strip"}>
                                        <gl-menu-item value="strip">Strip</gl-menu-item>
                                        <gl-menu-item value="tray">Tray</gl-menu-item>
                                    </gl-combobox>
                                </gl-field>
                                <gl-field
                                    label="Step distance"
                                    validation-message=${validation_errors?.["step_distance"]}
                                    caption="Distance to travel after each pick, typically matches the distance between parts in the tape">
                                    ${xyField(step_distance, "step_distance")}
                                </gl-field>
                                <gl-field
                                    label="Major step distance"
                                    validation-message=${validation_errors?.["major_step_distance"]}
                                    ?hidden=${mode !== "tray"}
                                    caption="Distance to travel after stride picks, used to move to the next row (or column) of parts in a tray feeder">
                                    ${xyField(major_step_distance, "major_step_distance")}
                                </gl-field>
                                <gl-field
                                    label="Stride"
                                    validation-message=${validation_errors?.["stride"]}
                                    ?hidden=${mode !== "tray"}
                                    caption="Number of parts per row (or column) in a tray feeder. Every time this number of parts is picked, the feeder will move by major step distance.">
                                    <gl-text-input type="number" name="stride" value=${stride} step="1"></gl-text-input>
                                </gl-field>
                                <gl-field
                                    label="Total"
                                    validation-message=${validation_errors?.["total"]}
                                    caption="Total number of parts in this feeder">
                                    <gl-text-input type="number" name="total" value=${total} step="1"></gl-text-input>
                                </gl-field>
                                <gl-field
                                    label="Count"
                                    validation-message=${validation_errors?.["count"]}
                                    caption="Number of parts already picked">
                                    <gl-text-input type="number" name="count" value=${count} step="1"></gl-text-input>
                                </gl-field>
                            </gl-stack>
                        </form>
                    </gl-panel>
                </gl-center>
                ${_buttons.restart()} ${_buttons.confirmConfig(!!is_configured)}`,
            review: [
                dl.list(
                    dl.field("Name", dl.text(_name)),
                    dl.field("Position & rotation", dl.xyzr(position, rotation)),
                    dl.field("Part", dl.text(part)),
                    dl.field("Nozzle", dl.text(nozzle)),
                    dl.field("Mode", dl.text(mode)),
                    dl.field("Step distance", dl.xy(step_distance)),
                    dl.field("Major step distance", dl.xy(major_step_distance)),
                    dl.field("Stride", dl.text(stride)),
                    dl.field("Total", dl.text(total)),
                    dl.field("Count", dl.text(count)),
                ),
                _buttons.restart(),
                _buttons.finish(),
            ],
            done: html`done`,
        }[_state];

        return html`<df-step-layout label="Setup strip feeder : ${_name}">
            ${parts} ${_buttons.cancelAndBusy()}
        </df-step-layout>`;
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

        const data = getFormData(form);

        FieldDataHelpers.xyToVec2(data, "step_distance");
        FieldDataHelpers.xyToVec2(data, "major_step_distance");

        console.log(data);

        await stripActions.setConfig(this._name, data as unknown as ConfigUpdates);
    }
}
