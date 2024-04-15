/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { LitElement, css, html } from "lit";
import { customElement, query } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import { GlimmerStateController } from "./controllers/glimmer-state";
import "./debug-show-object";
import "./shoelace";
import baseStyles from "./styles/base";
import { SlInput } from "./shoelace";
import type { AxisState } from "../core/rpc/machine";

@customElement("gl-machine-control")
export class GlMachineControl extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: flex;
                flex-direction: column;
                gap: var(--sl-spacing-small);
                padding: var(--sl-spacing-x-small) var(--sl-spacing-small);
            }

            sl-button {
                align-self: end;
            }
        `,
    ];

    private _glimmerState = new GlimmerStateController(this);

    @query("form")
    private _form!: HTMLFormElement;

    override connectedCallback(): void {
        super.connectedCallback();
    }

    private async _onAxisChange() {
        if (!this._form.checkValidity()) {
            return;
        }

        const axis_data = serialize(this._form);

        await glimmer.rpc.machine.move(axis_data);
        await glimmer.refreshMachineStatus();
    }

    private async _homeAxis(axis: string) {
        await glimmer.rpc.machine.home({ [axis]: true });
        await glimmer.refreshMachineStatus();
    }

    override render() {
        const s = this._glimmerState.value.machineStatus;

        if (!s.connected) {
            return html`
                <div class="connection-info">
                    <sl-alert variant="danger" open
                        ><strong>Not connected</strong>
                    </sl-alert>
                </div>
            `;
        } else {
            return html`
                <form @submit=${(e: Event) => e.preventDefault()}>
                    <sl-card>
                        <div slot="header">Axes</div>
                        ${this._renderAxisControl({
                            name: "x",
                            label: "X",
                            min: 0,
                            max: 500,
                            step: 0.01,
                            moveStep: 5,
                            extents: ["left", "right"],
                        })}
                        ${this._renderAxisControl({
                            name: "y",
                            label: "Y",
                            min: 0,
                            max: 500,
                            step: 0.01,
                            moveStep: 5,
                            extents: ["down", "up"],
                        })}
                        ${this._renderAxisControl({
                            name: "z",
                            label: "Z",
                            min: 0,
                            max: 100,
                            step: 0.01,
                            moveStep: 1,
                            extents: ["down", "up"],
                        })}
                    </sl-card>
                </form>
            `;
        }
    }

    private _renderAxisControl(options: {
        name: string;
        label: string;
        min: number;
        max: number;
        step: number;
        moveStep: number;
        extents: [string, string];
    }) {
        const s = this._glimmerState.value.machineStatus;

        let axis: AxisState = {
            kind: "linear",
            homed: false,
            position: "0",
            reported_position: "0",
        };

        if ("state" in s) {
            axis = s.state.axes[options.name] ?? axis;
        }

        const axisPos = parseFloat(axis.position).toFixed(2);
        const axisReportedPos = parseFloat(axis.reported_position).toFixed(2);

        const getInput = (): SlInput => {
            const elm = this.shadowRoot?.querySelector<SlInput>(
                `sl-input[name=${options.name}]`,
            );
            if (!elm) {
                throw Error("Could not find input element!");
            }
            return elm;
        };

        const moveMin = async () => {
            const input = getInput();
            input.value = options.min.toFixed(2);
            await this._onAxisChange();
        };
        const moveMax = async () => {
            const input = getInput();
            input.value = options.max.toFixed(2);
            await this._onAxisChange();
        };
        const moveNegative = async () => {
            const input = getInput();
            input.value = Math.max(
                options.min,
                input.valueAsNumber - options.moveStep,
            ).toFixed(2);
            await this._onAxisChange();
        };
        const movePositive = async () => {
            const input = getInput();
            input.value = Math.min(
                options.max,
                input.valueAsNumber + options.moveStep,
            ).toFixed(2);
            await this._onAxisChange();
        };
        const home = async () => {
            await this._homeAxis(options.name);
        };

        return html`<sl-input
                name=${options.name}
                label=${options.label}
                value=${axisPos}
                help-text="${axisReportedPos}"
                type="number"
                min=${options.min}
                max=${options.max}
                step=${options.step}
                no-spin-buttons
                @sl-change=${this._onAxisChange}></sl-input>
            <sl-button-group label="${options.label} controls">
                <sl-tooltip content="Move to minimum position">
                    <sl-button @click=${moveMin}
                        ><gl-icon>first_page</gl-icon></sl-button
                    ></sl-tooltip
                >
                <sl-tooltip content="Jog ${options.extents[0]}">
                    <sl-button @click=${moveNegative}
                        ><gl-icon>navigate_before</gl-icon></sl-button
                    >
                </sl-tooltip>
                <sl-tooltip content="Home axis">
                    <sl-button @click=${home}
                        ><gl-icon>home</gl-icon></sl-button
                    >
                </sl-tooltip>
                <sl-tooltip content="Jog ${options.extents[1]}">
                    <sl-button @click=${movePositive}
                        ><gl-icon>navigate_next</gl-icon></sl-button
                    >
                </sl-tooltip>
                <sl-tooltip content="Move to maximum position">
                    <sl-button @click=${moveMax}
                        ><gl-icon>last_page</gl-icon></sl-button
                    >
                </sl-tooltip>
            </sl-button-group>`;
    }
}
