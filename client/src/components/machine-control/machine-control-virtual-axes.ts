/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { isNumber } from "@glimmer/common/types";
import { useSelector } from "@glimmer/common/yrsa";
import { GlButton, GlimmerElement, GlTextInput } from "@glimmer/elements";
import { element, html, ifDefined, live, nothing, numberAttribute, query } from "@glimmer/lit";
import { motionStore, type AxisState } from "@glimmer/stores/motion";
import styles from "./machine-control-virtual-axes.styles";

@element
export class GlMachineControlVirtualAxes extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @numberAttribute()
    public zJogStep: number = 1;

    @numberAttribute()
    public rJogStep: number = 10;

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
                <div slot="title">Virtual axes</div>
                <form @submit=${this._handleFormSubmit} @change=${this._handleFormChange}>
                    <gl-stack horizontal>
                        ${this._renderNozzleControls("left", axes)} ${this._renderNozzleControls("right", axes)}
                    </gl-stack>
                </form>
            </gl-panel>
        `;
    }

    private _renderNozzleControls(which: "left" | "right", axes: Record<string, AxisState>) {
        return html`<gl-stack>
            <h2>${uppercaseFirstLetter(which)}</h2>
            <gl-stack horizontal spacing="2">
                <gl-stack spacing="2" @click=${this._handleButtonClick}>
                    <gl-button data-axis="z_${which}" data-action="jog-up" icon="north"></gl-button>
                    <gl-button data-axis="z_${which}" data-action="jog-home" icon="home"></gl-button>
                    <gl-button data-axis="z_${which}" data-action="jog-down" icon="south"></gl-button>
                </gl-stack>
                <gl-stack spacing="2" @click=${this._handleButtonClick}>
                    <gl-button data-axis="r_${which}" data-action="jog-ccw" icon="rotate_left"></gl-button>
                    <gl-button data-axis="r_${which}" data-action="jog-zero" icon="circle"></gl-button>
                    <gl-button data-axis="r_${which}" data-action="jog-cw" icon="rotate_right"></gl-button>
                </gl-stack>
                <gl-stack></gl-stack>
                <gl-stack class="inputs" spacing="2">
                    ${this._renderAxisInput({
                        label: "Z",
                        name: `z_${which}`,
                        val: axes[`z_${which}`]?.position ?? 0,
                        min: 0,
                        max: 100,
                        step: 0.01,
                        unit: "mm",
                    })}
                    ${this._renderAxisInput({
                        label: "R",
                        name: `r_${which}`,
                        val: axes[`r_${which}`]?.position ?? 0,
                        step: 0.01,
                        unit: "deg",
                    })}
                </gl-stack>
            </gl-stack>
        </gl-stack>`;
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

        return html` <gl-field label=${opts.label} horizontal>
            <gl-text-input
                horizontal
                label=${opts.label}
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

        const zstep = this.zJogStep;
        const rstep = this.rJogStep;

        switch (action) {
            case "jog-up":
                return await this._jog(axis, zstep);
            case "jog-down":
                return await this._jog(axis, -zstep);
            case "jog-home":
                return await this._home({ [axis]: true });
            case "jog-ccw":
                return await this._jog(axis, -rstep);
            case "jog-cw":
                return await this._jog(axis, rstep);
            case "jog-zero":
                return await this._jog(axis, 0, true);
        }
    }

    private async _home(axes: Record<string, boolean>) {
        await motionStore.get().home(axes);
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

    private async _jog(axis: string, amount: number, absolute: boolean = false) {
        const field = this._form[axis] as GlTextInput;
        const currentVal = field.valueAsNumber;
        const newVal = absolute ? amount : currentVal + amount;

        this._setFieldValue(field, newVal, 2);

        await motionStore.get().move({
            [axis]: newVal,
        });
    }

    private _setFieldValue(field: GlTextInput, val: number, places: number = 2) {
        const min = field.min ?? -Infinity;
        const max = field.max ?? +Infinity;
        val = Math.max(Math.min(val, max), min);
        field.value = val.toFixed(places);
    }
}
