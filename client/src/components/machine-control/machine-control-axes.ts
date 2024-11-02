/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isNumber } from "@glimmer/common/types";
import { useSelector } from "@glimmer/common/yrsa";
import { GlButton, GlimmerElement, GlTextInput } from "@glimmer/elements";
import { element, html, ifDefined, live, nothing, numberAttribute, query } from "@glimmer/lit";
import { motionStore } from "@glimmer/stores/motion";
import styles from "./machine-control-axes.styles";

@element
export class GlMachineControlAxes extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @numberAttribute()
    public xyJogStep: number = 10;

    @numberAttribute()
    public zJogStep: number = 1;

    @numberAttribute()
    public abJogStep: number = 10;

    @query("form", true)
    private _form!: HTMLFormElement;

    private _axes = useSelector(
        this,
        motionStore.select((state) => state.controller?.axes ?? {}),
    );

    protected override render() {
        const axes = this._axes.get();

        if (!axes) {
            return nothing;
        }

        return html`
            <gl-panel>
                <div slot="title">Physical axes</div>
                <form
                    @submit=${this._handleFormSubmit}
                    @change=${this._handleFormChange}
                    @click=${this._handleButtonClick}>
                    <gl-stack horizontal spacing="3" align-items="flex-start">
                        <gl-stack spacing="3">
                            <div class="xy-jog">
                                <gl-button data-axis="xy" data-action="jog-nw" icon="north_west"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-n" icon="north"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-ne" icon="north_east"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-w" icon="west"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-xy-home" icon="home"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-e" icon="east"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-sw" icon="south_west"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-s" icon="south"></gl-button>
                                <gl-button data-axis="xy" data-action="jog-se" icon="south_east"></gl-button>
                            </div>
                            <gl-stack horizontal spacing="2">
                                <gl-button data-axis="a" data-action="jog-ccw" icon="rotate_left"></gl-button>
                                <gl-button data-axis="a" data-action="jog-zero" icon="circle"></gl-button>
                                <gl-button data-axis="a" data-action="jog-cw" icon="rotate_right"></gl-button>
                            </gl-stack>
                            <gl-stack horizontal spacing="2">
                                <gl-button data-axis="b" data-action="jog-ccw" icon="rotate_left"></gl-button>
                                <gl-button data-axis="b" data-action="jog-zero" icon="circle"></gl-button>
                                <gl-button data-axis="b" data-action="jog-cw" icon="rotate_right"></gl-button>
                            </gl-stack>
                        </gl-stack>
                        <gl-stack spacing="2">
                            <gl-button data-axis="z" data-action="jog-up" icon="north"></gl-button>
                            <gl-button data-axis="z" data-action="jog-home" icon="home"></gl-button>
                            <gl-button data-axis="z" data-action="jog-down" icon="south"></gl-button>
                        </gl-stack>
                        <gl-stack></gl-stack>
                        <gl-stack spacing="2" class="inputs" flex="1">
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
                                step: 0.01,
                                unit: "deg",
                            })}
                            ${this._renderAxisInput({
                                label: "B",
                                name: "b",
                                val: axes["b"]?.position ?? 0,
                                step: 0.01,
                                unit: "deg",
                            })}
                        </gl-stack>
                    </gl-stack>
                </form>
            </gl-panel>
        `;
    }

    private _renderAxisInput(opts: {
        label: string;
        name: string;
        val: string | number;
        min?: number;
        max?: number;
        step: number;
        unit: string;
    }) {
        const val = (isNumber(opts.val) ? opts.val : parseFloat(opts.val)).toFixed(2);

        return html`<gl-field horizontal label=${opts.label}>
            <gl-text-input
                name=${opts.name}
                type="number"
                .value=${live(val)}
                min=${ifDefined(opts.min)}
                max=${ifDefined(opts.max)}
                step=${opts.step}>
                <span slot="suffix">${opts.unit}</span>
            </gl-text-input>
        </gl-field>`;
    }

    private async _handleButtonClick(e: PointerEvent) {
        const { axis, action } = (e.target as HTMLElement).closest<GlButton>("gl-button")?.dataset ?? {};
        if (!axis || !action) {
            return;
        }

        const step = this.xyJogStep;
        const zstep = this.zJogStep;
        const abstep = this.xyJogStep;

        switch (action) {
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
            case "jog-up":
                return await this._jog(axis, zstep);
            case "jog-down":
                return await this._jog(axis, -zstep);
            case "jog-home":
                return await this._home({ [axis]: true });
            case "jog-ccw":
                return await this._jog(axis, -abstep);
            case "jog-cw":
                return await this._jog(axis, abstep);
            case "jog-zero":
                return await this._jog(axis, 0, true);
        }
    }

    private _handleFormSubmit(e: SubmitEvent) {
        e.preventDefault();
    }

    private async _handleFormChange(e: Event) {
        const field = (e.target as HTMLElement).closest<GlTextInput>("gl-text-input");
        if (!field) {
            return;
        }

        await motionStore.get().move({
            [field.name]: field.valueAsNumber,
        });
    }

    private async _home(axes: { x?: true; y?: true; z?: true }) {
        await motionStore.get().home(axes);
    }

    private async _jog(axis: string, amount: number, absolute: boolean = false) {
        const field = this._form[axis] as GlTextInput;
        const currentVal = field.valueAsNumber;
        let newVal = absolute ? amount : currentVal + amount;

        newVal = this._setFieldValue(field, newVal, 2);

        await motionStore.get().move({
            [axis]: newVal,
        });
    }

    private async _jogXY(x: number, y: number) {
        const xField = this._form["x"] as GlTextInput;
        const yField = this._form["y"] as GlTextInput;

        x = this._setFieldValue(xField, xField.valueAsNumber + x);
        y = this._setFieldValue(yField, yField.valueAsNumber + y);

        await motionStore.get().move({ x, y });
    }

    private _setFieldValue(field: GlTextInput, val: number, places: number = 2): number {
        const min = field.min ?? -Infinity;
        const max = field.max ?? +Infinity;
        val = Math.max(Math.min(val, max), min);
        field.value = val.toFixed(places);
        return val;
    }
}
