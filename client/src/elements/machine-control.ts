/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { LitElement, css, html, type PropertyValueMap } from "lit";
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
import type { GlHomeAxesEvent } from "./internals/events";
import { isNumber } from "../base/types";

@customElement("gl-machine-control")
export class GlMachineControl extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: flex;
                flex-direction: column;
                gap: var(--sl-spacing-small);
                padding: var(--sl-spacing-small);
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

    private async _handleHomeAxes(e: GlHomeAxesEvent) {
        const axes = e.detail.axes;
        await glimmer.rpc.machine.home(axes);
    }

    override render() {
        const s = this._glimmerState.value.machineStatus;

        if (!s.connected || !s.controller) {
            return html`
                <div class="connection-info">
                    <sl-alert variant="danger" open><strong>Not connected</strong> </sl-alert>
                </div>
            `;
        } else {
            return html`<form
                @submit=${(e: Event) => {
                    e.preventDefault();
                }}>
                <gl-axis-controls
                    .axes=${s.controller.axes}
                    @gl-change=${this._handleAxisChange}
                    @gl-home-axes=${this._handleHomeAxes}></gl-axis-controls>
            </form>`;
        }
    }
}

@customElement("gl-axis-controls")
export class GlAxisControls extends LitElement {
    static override styles = [
        baseStyles,
        css`
            .body {
                display: grid;
                grid-template-columns: repeat(3, min-content);
                gap: 1rem;
            }

            sl-button {
                width: var(--sl-input-height-medium);
                height: var(--sl-input-height-medium);

                &::part(base) {
                    width: 100%;
                    height: 100%;
                    display: grid;
                    align-items: center;
                    align-content: center;
                    line-height: 0;
                }
                &::part(label) {
                    display: block;
                    line-height: 0;
                }
            }

            .xy-jog {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
            }

            .z-jog {
                display: grid;
                grid-template-columns: 1fr;
            }

            .xyz-inputs {
                display: block;

                & sl-input {
                    --gap-width: 1rem;
                    &::part(form-control) {
                        display: grid;
                        grid-template-columns: min-content 14ch;
                        gap: var(--sl-spacing-3x-small) var(--gap-width);
                        align-items: center;
                    }
                    &::part(input) {
                        text-align: right;
                        width: 100%;
                    }

                    span {
                        user-select: none;
                    }
                }
            }
        `,
    ];

    static formAssociated = true;
    private internals: ElementInternals = this.attachInternals();

    @property({ attribute: false })
    public axes!: Record<string, AxisState>;

    @property({ attribute: "xy-jog-step", type: Number })
    public xyJogStep: number = 10;

    @property({ attribute: "z-jog-step", type: Number })
    public zJogStep: number = 1;

    @query("form")
    protected _form!: HTMLFormElement;

    @query("sl-input[name=x]", true)
    protected _xInput!: SlInput;

    @query("sl-input[name=y]", true)
    protected _yInput!: SlInput;

    @query("sl-input[name=z]", true)
    protected _zInput!: SlInput;

    protected override async firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>) {
        super.firstUpdated(_changedProperties);
        await this.updateComplete;
        this._updateInternals(false);
    }

    protected _updateInternals(emit: boolean = true) {
        if (!this._form.checkValidity()) {
            console.warn("Form invalid");
            return;
        }

        const data = new FormData(this._form);
        this.internals.setFormValue(data);

        if (emit) {
            emitGlEvent(this, "gl-change");
        }
    }

    protected override render() {
        return html`
            <form @submit=${(e: Event) => e.preventDefault()}>
                <sl-card>
                    <div slot="header">Axes</div>
                    <div class="body">
                        <div class="xy-jog" @click=${this._handleButtonClick}>
                            <sl-tooltip content="Move back and left"
                                ><sl-button name="jog-nw"><gl-icon>north_west</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move back"
                                ><sl-button name="jog-n"><gl-icon>north</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move back and right"
                                ><sl-button name="jog-ne"><gl-icon>north_east</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move left"
                                ><sl-button name="jog-w"><gl-icon>west</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Home X&amp;Y"
                                ><sl-button name="jog-xy-home"><gl-icon>home</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move right"
                                ><sl-button name="jog-e"><gl-icon>east</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move forward and left"
                                ><sl-button name="jog-sw"><gl-icon>south_west</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move forward"
                                ><sl-button name="jog-s"><gl-icon>south</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move forward and right"
                                ><sl-button name="jog-se"><gl-icon>south_east</gl-icon></sl-button></sl-tooltip
                            >
                        </div>
                        <div class="z-jog" @click=${this._handleButtonClick}>
                            <sl-tooltip content="Move Z up"
                                ><sl-button name="jog-z-up"><gl-icon>north</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Home Z"
                                ><sl-button name="jog-z-home"><gl-icon>home</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Move Z down"
                                ><sl-button name="jog-z-down"><gl-icon>south</gl-icon></sl-button></sl-tooltip
                            >
                        </div>
                        <div class="xyz-inputs" @sl-change=${this._handleInputChange}>
                            ${this._renderAxisInput({
                                label: "X",
                                name: "x",
                                val: this.axes["x"]?.position ?? 0,
                                min: 0,
                                max: 500,
                                step: 0.01,
                            })}
                            ${this._renderAxisInput({
                                label: "Y",
                                name: "y",
                                val: this.axes["y"]?.position ?? 0,
                                min: 0,
                                max: 500,
                                step: 0.01,
                            })}
                            ${this._renderAxisInput({
                                label: "Z",
                                name: "z",
                                val: this.axes["z"]?.position ?? 0,
                                min: 0,
                                max: 100,
                                step: 0.01,
                            })}
                        </div>
                    </div>
                </sl-card>
            </form>
        `;
    }

    protected _renderAxisInput(opts: {
        label: string;
        name: string;
        val: string | number;
        min: number;
        max: number;
        step: number;
    }) {
        const val = (isNumber(opts.val) ? opts.val : parseFloat(opts.val)).toFixed(2);

        return html`<sl-input
            label=${opts.label}
            name=${opts.name}
            type="number"
            value=${val}
            min=${opts.min.toFixed(2)}
            max=${opts.max.toFixed(2)}
            step=${opts.step}
            no-spin-buttons
            ><span slot="suffix">mm</span></sl-input
        >`;
    }

    protected _handleInputChange(e: SlChangeEvent) {
        e.stopPropagation();
        this._updateInternals();
    }

    protected _handleButtonClick(e: PointerEvent) {
        const button = (e.target as HTMLElement).closest("sl-button");
        if (!button) {
            return;
        }

        const step = this.xyJogStep;
        const zstep = this.zJogStep;

        switch (button.name) {
            case "jog-n":
                return this._jogXY(0, step);
            case "jog-s":
                return this._jogXY(0, -step);
            case "jog-e":
                return this._jogXY(step, 0);
            case "jog-w":
                return this._jogXY(-step, 0);
            case "jog-ne":
                return this._jogXY(step, step);
            case "jog-nw":
                return this._jogXY(-step, step);
            case "jog-se":
                return this._jogXY(step, -step);
            case "jog-sw":
                return this._jogXY(-step, -step);
            case "jog-z-up":
                return this._jogZ(zstep);
            case "jog-z-down":
                return this._jogZ(-zstep);
            case "jog-xy-home":
                return this._home({ x: true, y: true });
            case "jog-z-home":
                return this._home({ z: true });
        }
    }

    protected _home(axes: { x?: true; y?: true; z?: true }) {
        emitGlEvent(this, "gl-home-axes", { detail: { axes } });
    }

    protected _jogXY(x: number, y: number) {
        this._setInputValue(this._xInput, this._xInput.valueAsNumber + x);
        this._setInputValue(this._yInput, this._yInput.valueAsNumber + y);
        this._updateInternals();
    }

    protected _jogZ(z: number) {
        this._setInputValue(this._zInput, this._zInput.valueAsNumber + z);
        this._updateInternals();
    }

    protected _setInputValue(input: SlInput, val: number, places: number = 2) {
        const min = parseFloat(input.min.toString());
        const max = parseFloat(input.max.toString());
        val = Math.max(Math.min(val, max), min);
        input.value = val.toFixed(places);
    }
}
