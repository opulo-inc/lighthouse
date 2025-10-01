/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isNumber } from "@glimmer/common/types";
import { attribute, dotProperty, element, html, ifDefined, live, nothing, property, query, state } from "@glimmer/lit";

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { GlButton, GlimmerElement, GlMenu, GlTextInput } from "@glimmer/elements";
import type { JoggerXY, JoggerXYZ } from "../common/jogger";
import styles from "./jogger.styles";

type JogStep = "0.01" | "0.1" | "1" | "5" | "10" | "20" | "50";

@element
export class DfJogger extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @dotProperty()
    jogger?: JoggerXYZ | JoggerXY;

    @dotProperty()
    adjustPosition!: (position: Vec2 | Vec3) => Promise<void>;

    @attribute()
    public name: string | null = null;

    @property()
    public jogStep: JogStep = "1";

    @query("form", true)
    private _form!: HTMLFormElement;

    @state()
    private _pending: Promise<unknown> | null = null;

    @state()
    private _targetPosition: [number, number, number] | [number, number] | null = null;

    protected override render() {
        const { jogger } = this;
        const { name: elementName, jogStep, _pending } = this;

        if (!jogger) {
            return nothing;
        }

        const { name: joggerName, position: actualPosition, target: updatedTargetPosition, is_moving } = jogger;

        const name = elementName ?? joggerName;

        const hasPending = !!_pending;

        /* TODO: This is a kind of goofy way of avoiding the host "stomping" over the target position. It prevents
         the input elements being updated to the host-sent value until there are *no* pending jog requests. It works
         well enough for now, but I'm sure there's some edge cases and better ways to implement this. */
        if (!hasPending || this._targetPosition == null) {
            this._targetPosition = updatedTargetPosition;
        }

        const [x, y, z] = this._targetPosition;
        const [x_, y_, z_] = actualPosition;

        const enableZ = z_ != undefined;
        const isMoving = is_moving || hasPending;

        const xInput = this._renderAxisInput({
            label: "X",
            name: "x",
            val: x ?? x_ ?? 0,
            actualVal: x_ ?? 0,
            min: 0,
            max: 500,
            step: 0.01,
            unit: "mm",
        });
        const yInput = this._renderAxisInput({
            label: "Y",
            name: "y",
            val: y ?? y_ ?? 0,
            actualVal: y_ ?? 0,
            min: 0,
            max: 500,
            step: 0.01,
            unit: "mm",
        });
        const zInput = enableZ
            ? this._renderAxisInput({
                  label: "Z",
                  name: "z",
                  val: z ?? z_ ?? 0,
                  actualVal: z_ ?? 0,
                  min: 0,
                  max: 100,
                  step: 0.01,
                  unit: "mm",
              })
            : nothing;

        return html`
            <gl-panel>
                <div slot="title">Jog ${name}</div>
                <gl-icon slot="icon">joystick</gl-icon>
                <gl-button slot="actions" inert action loading variant="ghost" ?hidden=${!isMoving}></gl-button>
                <gl-stack>
                    <form
                        @submit=${this._handleFormSubmit}
                        @change=${this._handleFormChange}
                        @click=${this._handleButtonClick}>
                        <gl-stack spacing="5">
                            <gl-stack horizontal spacing="5" align-items="flex-start">
                                <gl-stack spacing="2">
                                    <div class="xy-jog">
                                        <gl-button
                                            quiet
                                            data-axis="xy"
                                            data-action="jog-nw"
                                            icon="north_west"></gl-button>
                                        <gl-button quiet data-axis="y" data-action="jog-n" icon="north"></gl-button>
                                        <gl-button
                                            quiet
                                            data-axis="xy"
                                            data-action="jog-ne"
                                            icon="north_east"></gl-button>
                                        <gl-button quiet data-axis="x" data-action="jog-w" icon="west"></gl-button>
                                        <span></span>
                                        <gl-button quiet data-axis="x" data-action="jog-e" icon="east"></gl-button>
                                        <gl-button
                                            quiet
                                            data-axis="xy"
                                            data-action="jog-sw"
                                            icon="south_west"></gl-button>
                                        <gl-button quiet data-axis="y" data-action="jog-s" icon="south"></gl-button>
                                        <gl-button
                                            quiet
                                            data-axis="xy"
                                            data-action="jog-se"
                                            icon="south_east"></gl-button>
                                    </div>
                                </gl-stack>
                                ${enableZ
                                    ? html` <gl-stack spacing="2">
                                          <gl-button
                                              quiet
                                              data-axis="z"
                                              data-action="jog-z-up"
                                              icon="north"></gl-button>
                                          <gl-button variant="ghost" disabled inert></gl-button>
                                          <gl-button
                                              quiet
                                              data-axis="z"
                                              data-action="jog-z-down"
                                              icon="south"></gl-button>
                                      </gl-stack>`
                                    : nothing}
                                <gl-stack spacing="2" class="inputs"> ${xInput} ${yInput} ${zInput} </gl-stack>
                            </gl-stack>
                            <gl-stack class="step" horizontal align-items="center" spacing="3">
                                <gl-menu horizontal selected=${jogStep} @change=${this._handleStepChange}>
                                    <gl-menu-item value="0.01">0.01</gl-menu-item>
                                    <gl-menu-item value="0.1">0.1</gl-menu-item>
                                    <gl-menu-item value="1">1</gl-menu-item>
                                    <gl-menu-item value="5">5</gl-menu-item>
                                    <gl-menu-item value="10">10</gl-menu-item>
                                    <gl-menu-item value="20">20</gl-menu-item>
                                    <gl-menu-item value="50">50</gl-menu-item>
                                </gl-menu>
                                <div>mm</div>
                            </gl-stack>
                        </gl-stack>
                    </form>
                    <slot name="extras"></slot>
                </gl-stack>
            </gl-panel>
        `;
    }

    private _renderAxisInput(opts: {
        label: string;
        name: string;
        val: string | number;
        actualVal: string | number;
        min?: number;
        max?: number;
        step: number;
        unit: string;
    }) {
        const val = (isNumber(opts.val) ? opts.val : parseFloat(opts.val)).toFixed(2);
        const actualVal = isNumber(opts.actualVal) ? `${opts.actualVal.toFixed(2)}` : val;
        const caption = actualVal && actualVal != val ? actualVal : nothing;

        return html`<gl-field horizontal label=${opts.label}>
            <gl-text-input
                name=${opts.name}
                type="number"
                .value=${live(val)}
                min=${ifDefined(opts.min)}
                max=${ifDefined(opts.max)}
                step=${opts.step}>
                <span slot="prefix">${caption}</span>
                <span slot="suffix">${opts.unit}</span>
            </gl-text-input>
        </gl-field>`;
    }

    private async _handleButtonClick(e: PointerEvent) {
        const { action } = (e.target as HTMLElement).closest<GlButton>("gl-button")?.dataset ?? {};
        if (!action) {
            return;
        }

        switch (action) {
            case "jog-n":
                return await this._stepXY(0, 1);
            case "jog-s":
                return await this._stepXY(0, -1);
            case "jog-e":
                return await this._stepXY(1, 0);
            case "jog-w":
                return await this._stepXY(-1, 0);
            case "jog-ne":
                return await this._stepXY(1, 1);
            case "jog-nw":
                return await this._stepXY(-1, 1);
            case "jog-se":
                return await this._stepXY(1, -1);
            case "jog-sw":
                return await this._stepXY(-1, -1);
            case "jog-z-up":
                return await this._stepZ(1);
            case "jog-z-down":
                return await this._stepZ(-1);
        }
    }

    private get _jogStepAsNumber(): number {
        return parseFloat(this.jogStep) ?? 1;
    }

    private _handleStepChange(e: Event) {
        this.jogStep = ((e.target as GlMenu)?.selected as JogStep) ?? this.jogStep;
    }

    private _handleFormSubmit(e: SubmitEvent) {
        e.preventDefault();
    }

    private async _handleFormChange(e: Event) {
        const field = (e.target as HTMLElement).closest<GlTextInput>("gl-text-input");
        if (!field) {
            return;
        }

        await this._jog();
    }

    private async _stepXY(x: number, y: number) {
        this._stepField("x", x);
        this._stepField("y", y);
        await this._jog();
    }

    private async _stepZ(z: number) {
        this._stepField("z", z);
        await this._jog();
    }

    private _stepField(fieldName: string, direction: number) {
        const field = this._form[fieldName] as GlTextInput;

        if (!field) {
            throw new Error(`Field "${fieldName}" not found in form.`);
        }

        const step = this._jogStepAsNumber * direction;
        const min = field.min ?? -Infinity;
        const max = field.max ?? +Infinity;

        let val = field.valueAsNumber + step;
        val = Math.max(Math.min(val, max), min);

        field.value = val.toFixed(2);
    }

    private async _jog() {
        const xField = this._form["x"] as GlTextInput;
        const yField = this._form["y"] as GlTextInput;
        const zField = this._form["z"] as GlTextInput | undefined;

        const x = xField.valueAsNumber;
        const y = yField.valueAsNumber;
        const z = zField?.valueAsNumber || null;
        const _enableZ = z != undefined;

        if (_enableZ && isNumber(z)) {
            this._targetPosition = [x, y, z];
            await this._adjustPosition([x, y, z]);
        } else {
            this._targetPosition = [x, y];
            await this._adjustPosition([x, y]);
        }
    }

    private async _adjustPosition(position: Vec2 | Vec3) {
        const pending = this.adjustPosition(position);
        await this._trackPending(pending);
    }

    private async _trackPending(pending: Promise<unknown>) {
        this._pending = pending;
        await this._pending.finally(() => {
            if (this._pending == pending) {
                this._pending = null;
            }
        });
    }
}
