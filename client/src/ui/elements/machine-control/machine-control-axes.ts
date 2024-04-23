/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace";
import { html, nothing } from "lit";
import { customElement, property, query } from "lit/decorators.js";
import { HasSubForm, subForm, subFormChangedCallback, subform } from "../../../base/lit/sub-form";
import { isNumber } from "../../../base/types";
import { getGlimmer } from "../../../core/globals";
import type { AxisState } from "../../../core/rpc/machine";
import type { GlEvent } from "../../internals/events";
import { GlimmerElement } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import { SlInput } from "../../internals/shoelace";
import styles from "./machine-control-axes.styles";

@customElement("gl-machine-control-axes")
export class GlMachineControlsAxes extends HasSubForm(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @glimmerState("machine.controller.axes")
    protected axes?: Record<string, AxisState>;

    @property({ attribute: "xy-jog-step", type: Number })
    public xyJogStep: number = 10;

    @property({ attribute: "z-jog-step", type: Number })
    public zJogStep: number = 1;

    @property({ attribute: "ab-jog-step", type: Number })
    public abJogStep: number = 10;

    @query("sl-input[name=x]", true)
    protected _x!: SlInput;

    @query("sl-input[name=y]", true)
    protected _y!: SlInput;

    @query("sl-input[name=z]", true)
    protected _z!: SlInput;

    @query("sl-input[name=a]", true)
    protected _a!: SlInput;

    @query("sl-input[name=b]", true)
    protected _b!: SlInput;

    protected override render() {
        const axes = this.axes;

        if (!axes) {
            return nothing;
        }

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
                        <div class="ab-jog" @click=${this._handleButtonClick}>
                            <sl-tooltip content="Rotate A nozzle left"
                                ><sl-button name="jog-a-ccw"><gl-icon>rotate_left</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Center A nozzle"
                                ><sl-button name="jog-a-home"><gl-icon>circle</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Rotate A nozzle right"
                                ><sl-button name="jog-a-cw"><gl-icon>rotate_right</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Rotate B nozzle left"
                                ><sl-button name="jog-b-ccw"><gl-icon>rotate_left</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Center B nozzle"
                                ><sl-button name="jog-b-home"><gl-icon>circle</gl-icon></sl-button></sl-tooltip
                            >
                            <sl-tooltip content="Rotate B nozzle right"
                                ><sl-button name="jog-b-cw"><gl-icon>rotate_right</gl-icon></sl-button></sl-tooltip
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
                                val: axes["x"]?.position ?? 0,
                                min: 0,
                                max: 500,
                                step: 0.01,
                                unit: "mm",
                            })}
                            ${this._renderAxisInput({
                                label: "Y",
                                name: "y",
                                val: axes["y"]?.position ?? 0,
                                min: 0,
                                max: 500,
                                step: 0.01,
                                unit: "mm",
                            })}
                            ${this._renderAxisInput({
                                label: "Z",
                                name: "z",
                                val: axes["z"]?.position ?? 0,
                                min: 0,
                                max: 100,
                                step: 0.01,
                                unit: "mm",
                            })}
                            ${this._renderAxisInput({
                                label: "A",
                                name: "a",
                                val: axes["a"]?.position ?? 0,
                                min: -360,
                                max: 360,
                                step: 0.01,
                                unit: "deg",
                            })}
                            ${this._renderAxisInput({
                                label: "B",
                                name: "b",
                                val: axes["b"]?.position ?? 0,
                                min: -360,
                                max: 360,
                                step: 0.01,
                                unit: "deg",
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
        unit: string;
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
            ><span slot="suffix">${opts.unit}</span></sl-input
        >`;
    }

    protected async _handleButtonClick(e: PointerEvent) {
        const button = (e.target as HTMLElement).closest("sl-button");
        if (!button) {
            return;
        }

        const step = this.xyJogStep;
        const zstep = this.zJogStep;
        const abstep = this.xyJogStep;

        switch (button.name) {
            case "jog-n":
                return await this._jogXY(0, step);
            case "jog-s":
                return await this._jogXY(0, -step);
            case "jog-e":
                return await this._jogXY(step, 0);
            case "jog-w":
                return await this._jogXY(-step, 0);
            case "jog-ne":
                return await this._jogXY(step, step);
            case "jog-nw":
                return await this._jogXY(-step, step);
            case "jog-se":
                return await this._jogXY(step, -step);
            case "jog-sw":
                return await this._jogXY(-step, -step);
            case "jog-xy-home":
                return await this._home({ x: true, y: true });
            case "jog-z-up":
                return await this._jog(this._z, zstep);
            case "jog-z-down":
                return await this._jog(this._z, -zstep);
            case "jog-z-home":
                return await this._home({ z: true });
            case "jog-a-ccw":
                return await this._jog(this._a, -abstep);
            case "jog-a-cw":
                return await this._jog(this._a, abstep);
            case "jog-a-home":
                return await this._jog(this._a, 0, true);
            case "jog-b-ccw":
                return await this._jog(this._b, -abstep);
            case "jog-b-cw":
                return await this._jog(this._b, abstep);
            case "jog-b-home":
                return await this._jog(this._b, 0, true);
        }
    }

    protected async _home(axes: { x?: true; y?: true; z?: true }) {
        await getGlimmer().rpc.machine.home(axes);
    }

    protected async _move() {
        if (!this[subForm]) {
            return;
        }
        const axes = serialize(this[subForm]);

        await getGlimmer().rpc.machine.move(axes);
    }

    protected async _jog(input: SlInput, amount: number, absolute: boolean = false) {
        const val = absolute ? amount : input.valueAsNumber + amount;
        this._setInputValue(input, val);
        await this._move();
    }

    protected async _jogXY(x: number, y: number) {
        this._setInputValue(this._x, this._x.valueAsNumber + x);
        this._setInputValue(this._y, this._y.valueAsNumber + y);
        await this._move();
    }

    protected _setInputValue(input: SlInput, val: number, places: number = 2) {
        const min = parseFloat(input.min.toString());
        const max = parseFloat(input.max.toString());
        val = Math.max(Math.min(val, max), min);
        input.value = val.toFixed(places);
        this[subFormChangedCallback]();
    }
}

export type GlMachineControlAxesHomeEvent = GlEvent<{ axes: Record<string, true> }>;

declare global {
    interface GlobalGlEventMap {
        "gl-machine-control-axes:home": GlMachineControlAxesHomeEvent;
    }
}
