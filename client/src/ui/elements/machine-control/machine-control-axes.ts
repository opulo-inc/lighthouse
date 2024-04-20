/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import { customElement, property, query } from "lit/decorators.js";
import { HasSubForm, subFormChangedCallback, subform } from "../../../base/lit/sub-form";
import { isNumber } from "../../../base/types";
import type { AxisState } from "../../../core/rpc/machine";
import type { GlEvent } from "../../internals/events";
import { GlimmerElement, emit } from "../../internals/glimmer-element";
import { SlInput } from "../../internals/shoelace";
import styles from "./machine-control-axes.styles";

@customElement("gl-machine-controls-axes")
export class GlMachineControlsAxes extends HasSubForm(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ attribute: false })
    public axes!: Record<string, AxisState>;

    @property({ attribute: "xy-jog-step", type: Number })
    public xyJogStep: number = 10;

    @property({ attribute: "z-jog-step", type: Number })
    public zJogStep: number = 1;

    @query("sl-input[name=x]", true)
    protected _xInput!: SlInput;

    @query("sl-input[name=y]", true)
    protected _yInput!: SlInput;

    @query("sl-input[name=z]", true)
    protected _zInput!: SlInput;

    protected override render() {
        return html`
            <form ${subform()}>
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
                        <div class="xyz-inputs">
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
        this[emit]("gl-machine-control-axes:home", { detail: { axes } });
    }

    protected _jogXY(x: number, y: number) {
        this._setInputValue(this._xInput, this._xInput.valueAsNumber + x);
        this._setInputValue(this._yInput, this._yInput.valueAsNumber + y);
        this._emitChange();
    }

    protected _jogZ(z: number) {
        this._setInputValue(this._zInput, this._zInput.valueAsNumber + z);
        this._emitChange();
    }

    protected _setInputValue(input: SlInput, val: number, places: number = 2) {
        const min = parseFloat(input.min.toString());
        const max = parseFloat(input.max.toString());
        val = Math.max(Math.min(val, max), min);
        input.value = val.toFixed(places);
    }

    protected _emitChange() {
        this[subFormChangedCallback]({ emitChange: true });
    }
}

export type GlMachineControlAxesHomeEvent = GlEvent<{ axes: Record<string, true> }>;

declare global {
    interface GlobalGlEventMap {
        "gl-machine-control-axes:home": GlMachineControlAxesHomeEvent;
    }
}
