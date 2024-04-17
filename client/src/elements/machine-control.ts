/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { LitElement, css, html } from "lit";
import { customElement, property, query } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import { GlimmerStateController } from "./controllers/glimmer-state";
import "./debug-show-object";
import "./shoelace";
import baseStyles from "./styles/base";
import { SlInput } from "./shoelace";
import type { AxisState } from "../core/rpc/machine";
import { emitGlEvent } from "./internals/custom-event-helpers";
import type { SlChangeEvent } from "@shoelace-style/shoelace";
import type { GlAxisHomeEvent } from "./internals/events";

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

    private async _handleAxisChange() {
        if (!this._form.checkValidity()) {
            return;
        }

        const axis_data = serialize(this._form);

        await glimmer.rpc.machine.move(axis_data);
    }

    private async _handleAxisHome(e: GlAxisHomeEvent) {
        const axis = e.detail.name;
        await glimmer.rpc.machine.home({ [axis]: true });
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

        if ("controller" in s) {
            axis = s.controller.axes[options.name] ?? axis;
        }

        return html`<gl-axis-control
            .axis=${axis}
            name=${options.name}
            label=${options.label}
            min=${options.min}
            max=${options.max}
            step=${options.step}
            move-step=${options.moveStep}
            min-label=${options.extents[0]}
            max-label=${options.extents[1]}
            @gl-change=${this._handleAxisChange}
            @gl-axis-home=${this._handleAxisHome}></gl-axis-control>`;
    }
}

@customElement("gl-axis-control")
export class GlAxisControl extends LitElement {
    static get formAssociated() {
        return true;
    }
    private internals: ElementInternals;

    constructor() {
        super();
        this.internals = this.attachInternals();
    }

    @property({ attribute: false })
    axis!: AxisState;
    @property({ attribute: true })
    name: string = "";
    @property({ attribute: true })
    label: string = "";
    @property({ attribute: true, type: Number })
    min: number = 0;
    @property({ attribute: true, type: Number })
    max: number = 1;
    @property({ attribute: true, type: Number })
    step: number = 0.01;
    @property({ attribute: "move-step", type: Number })
    moveStep: number = 0.01;
    @property({ attribute: "min-label" })
    minLabel: string = "left";
    @property({ attribute: "max-label" })
    maxLabel: string = "right";

    public setToMin() {
        this._input.value = this.min.toFixed(2);
    }
    public setToMax() {
        this._input.value = this.max.toFixed(2);
    }
    public stepDown() {
        this._input.value = Math.max(
            this.min,
            this._input.valueAsNumber - this.moveStep,
        ).toFixed(2);
    }
    public stepUp() {
        this._input.value = Math.min(
            this.max,
            this._input.valueAsNumber + this.moveStep,
        ).toFixed(2);
    }
    public home() {
        emitGlEvent(this, "gl-axis-home", { detail: { name: this.name } });
    }

    @query("sl-input", true)
    private _input!: SlInput;

    protected override render() {
        const axisPos = parseFloat(this.axis.position).toFixed(2);
        this.internals.setFormValue(axisPos);

        // const axisReportedPos = parseFloat(this.axis.reported_position).toFixed(
        //     2,
        // );

        const buttonHandler = (fn: () => void) => {
            return async () => {
                await this._handleButtonClick(fn.bind(this));
            };
        };

        return html`<sl-input
                name=${this.name}
                label=${this.label}
                value=${axisPos}
                type="number"
                min=${this.min}
                max=${this.max}
                step=${this.step}
                no-spin-buttons
                @sl-change=${this._handleInputChange}></sl-input>
            <sl-button-group label="${this.label} controls">
                <sl-tooltip content="Move to minimum position">
                    <sl-button @click=${buttonHandler(this.setToMin)}
                        ><gl-icon>first_page</gl-icon></sl-button
                    ></sl-tooltip
                >
                <sl-tooltip content="Jog ${this.minLabel}">
                    <sl-button @click=${buttonHandler(this.stepDown)}
                        ><gl-icon>navigate_before</gl-icon></sl-button
                    >
                </sl-tooltip>
                <sl-tooltip content="Home axis">
                    <sl-button @click=${() => this.home()}
                        ><gl-icon>home</gl-icon></sl-button
                    >
                </sl-tooltip>
                <sl-tooltip content="Jog ${this.maxLabel}">
                    <sl-button @click=${buttonHandler(this.stepUp)}
                        ><gl-icon>navigate_next</gl-icon></sl-button
                    >
                </sl-tooltip>
                <sl-tooltip content="Move to maximum position">
                    <sl-button @click=${buttonHandler(this.setToMax)}
                        ><gl-icon>last_page</gl-icon></sl-button
                    >
                </sl-tooltip>
            </sl-button-group>`;
    }

    protected async _updateInteralsValue(emit: boolean = true) {
        // Wait for <sl-input> to finish processing any changes to the value
        // and its internal state before pushing this through.
        if (this._input.isUpdatePending) {
            await this._input.updateComplete;
        }

        if (!this._input.checkValidity()) {
            this.internals.setValidity(
                { customError: true },
                this._input.validationMessage,
            );
        } else {
            this.internals.setValidity({});
        }

        const value = this._input.valueAsNumber.toFixed(2);
        const currentValue = parseFloat(this.axis.position).toFixed(2);

        this.internals.setFormValue(value);

        if (value != currentValue && emit) {
            emitGlEvent(this, "gl-change");
        }
    }

    protected async _handleInputChange(e: SlChangeEvent) {
        e.stopPropagation();
        await this._updateInteralsValue();
    }

    protected async _handleButtonClick(fn: () => void) {
        fn();
        await this._updateInteralsValue();
    }
}
