/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    HasSubForm,
    customElement,
    html,
    live,
    nothing,
    property,
    query,
    subForm,
    subFormChangedCallback,
    subform,
    useStore,
    type SubFormChangedCallbackOptions,
} from "@glimmer/base/lit";
import { isNumber } from "@glimmer/base/types";
import { machineStore, type MachineState } from "@glimmer/core";
import { GlimmerElement } from "@glimmer/ui/internals";
import { serialize } from "@shoelace-style/shoelace";
import { GlButton } from "../../elements/button";
import "../../elements/layout";
import { GlTextInput } from "../../elements/text-input";
import styles from "./machine-control-axes.styles";

@customElement("gl-machine-control-axes")
export class GlMachineControlAxes extends HasSubForm(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ attribute: "xy-jog-step", type: Number })
    public xyJogStep: number = 10;

    @property({ attribute: "z-jog-step", type: Number })
    public zJogStep: number = 1;

    @property({ attribute: "ab-jog-step", type: Number })
    public abJogStep: number = 10;

    @query("gl-text-input[name=x]", true)
    protected _x!: GlTextInput;

    @query("gl-text-input[name=y]", true)
    protected _y!: GlTextInput;

    @query("gl-text-input[name=z]", true)
    protected _z!: GlTextInput;

    @query("gl-text-input[name=a]", true)
    protected _a!: GlTextInput;

    @query("gl-text-input[name=b]", true)
    protected _b!: GlTextInput;

    @useStore(machineStore)
    private state?: MachineState;

    protected override render() {
        const axes = this.state?.controller?.axes;

        if (!axes) {
            return nothing;
        }

        return html`
            <form ${subform()}>
                <sl-card>
                    <div slot="header">Axes</div>
                    <div class="body">
                        <div class="xy-jog" @click=${this._handleButtonClick}>
                            <gl-button name="jog-nw" icon="north_west"></gl-button>
                            <gl-button name="jog-n" icon="north"></gl-button>
                            <gl-button name="jog-ne" icon="north_east"></gl-button>
                            <gl-button name="jog-w" icon="west"></gl-button>
                            <gl-button name="jog-xy-home" icon="home"></gl-button>
                            <gl-button name="jog-e" icon="east"></gl-button>
                            <gl-button name="jog-sw" icon="south_west"></gl-button>
                            <gl-button name="jog-s" icon="south"></gl-button>
                            <gl-button name="jog-se" icon="south_east"></gl-button>
                        </div>
                        <div class="ab-jog" @click=${this._handleButtonClick}>
                            <gl-button name="jog-a-ccw" icon="rotate_left"></gl-button>
                            <gl-button name="jog-a-home" icon="circle"></gl-button>
                            <gl-button name="jog-a-cw" icon="rotate_right"></gl-button>
                            <gl-button name="jog-b-ccw" icon="rotate_left"></gl-button>
                            <gl-button name="jog-b-home" icon="circle"></gl-button>
                            <gl-button name="jog-b-cw" icon="rotate_right"></gl-button>
                        </div>
                        <div class="z-jog" @click=${this._handleButtonClick}>
                            <gl-button name="jog-z-up" icon="north"></gl-button>
                            <gl-button name="jog-z-home" icon="home"></gl-button>
                            <gl-button name="jog-z-down" icon="south"></gl-button>
                        </div>
                        <gl-stack class="xyz-inputs" spacing="2">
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
                        </gl-stack>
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

        return html`<gl-text-input
            horizontal
            label=${opts.label}
            name=${opts.name}
            type="number"
            .value=${live(val)}
            min=${opts.min}
            max=${opts.max}
            step=${opts.step}
            ><span slot="suffix">${opts.unit}</span></gl-text-input
        >`;
    }

    protected async _handleButtonClick(e: PointerEvent) {
        const button = (e.target as HTMLElement).closest<GlButton>("gl-button");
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
        await machineStore.home(axes);
    }

    protected async _move() {
        if (!this[subForm]) {
            return;
        }
        const formData = serialize(this[subForm]);

        await machineStore.move({
            x: formData["x"] as number,
            y: formData["y"] as number,
            z: formData["z"] as number,
            a: formData["a"] as number,
            b: formData["b"] as number,
        });
    }

    override [subFormChangedCallback](options?: SubFormChangedCallbackOptions) {
        super[subFormChangedCallback](options);
        void this._move();
    }

    protected async _jog(input: GlTextInput, amount: number, absolute: boolean = false) {
        const val = absolute ? amount : input.valueAsNumber + amount;
        this._setInputValue(input, val, 2);
        await this._move();
    }

    protected async _jogXY(x: number, y: number) {
        this._setInputValue(this._x, this._x.valueAsNumber + x, 2);
        this._setInputValue(this._y, this._y.valueAsNumber + y, 2);
        await this._move();
    }

    protected _setInputValue(input: GlTextInput, val: number, places: number = 2) {
        const min = parseFloat(input.min?.toString() ?? "0");
        const max = parseFloat(input.max?.toString() ?? "0");
        val = Math.max(Math.min(val, max), min);
        input.value = val.toFixed(places);
    }
}
