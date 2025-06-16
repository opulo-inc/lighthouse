/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isNumber } from "@glimmer/common/types";
import { useSelector } from "@glimmer/common/yrsa";
import { GlButton, GlimmerElement, GlMenu, GlTextInput } from "@glimmer/elements";
import { attribute, booleanAttribute, element, html, ifDefined, live, nothing, property, query } from "@glimmer/lit";
import { dogfoodStore, type PreflightJoggerName } from "../stores/dogfood";
import styles from "./jogger.styles";

type JogStep = "0.01" | "0.1" | "1" | "5" | "10" | "20" | "50";

@element
export class GlDogfoodJogger extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    public which: PreflightJoggerName = "head";

    @booleanAttribute()
    public enableZ = false;

    @property()
    public jogStep: JogStep = "1";

    @query("form", true)
    private _form!: HTMLFormElement;

    private _positions = useSelector(
        this,
        dogfoodStore.select(({ machine: { head_position, left_nozzle, right_nozzle } }) => ({
            head: head_position,
            left: left_nozzle.position,
            right: right_nozzle.position,
        })),
    );

    protected override render() {
        const { which } = this;
        const positions = this._positions.get();

        let title;
        let position;
        switch (which) {
            case "left":
                position = positions.left;
                title = "Left nozzle";
                break;
            case "right":
                position = positions.right;
                title = "Right nozzle";
                break;
            default:
                position = positions.head;
                title = "Head";
                break;
        }

        const [x, y, z] = position;

        return html`
            <gl-panel>
                <div slot="title">${title}</div>
                <form
                    @submit=${this._handleFormSubmit}
                    @change=${this._handleFormChange}
                    @click=${this._handleButtonClick}>
                    <gl-stack spacing="5">
                        <gl-stack horizontal spacing="5" align-items="flex-start">
                            <gl-stack spacing="3">
                                <div class="xy-jog">
                                    <gl-button quiet data-axis="xy" data-action="jog-nw" icon="north_west"></gl-button>
                                    <gl-button quiet data-axis="y" data-action="jog-n" icon="north"></gl-button>
                                    <gl-button quiet data-axis="xy" data-action="jog-ne" icon="north_east"></gl-button>
                                    <gl-button quiet data-axis="x" data-action="jog-w" icon="west"></gl-button>
                                    <span></span>
                                    <gl-button quiet data-axis="x" data-action="jog-e" icon="east"></gl-button>
                                    <gl-button quiet data-axis="xy" data-action="jog-sw" icon="south_west"></gl-button>
                                    <gl-button quiet data-axis="y" data-action="jog-s" icon="south"></gl-button>
                                    <gl-button quiet data-axis="xy" data-action="jog-se" icon="south_east"></gl-button>
                                </div>
                            </gl-stack>
                            ${this.enableZ
                                ? html` <gl-stack spacing="2">
                                      <gl-button quiet data-axis="z" data-action="jog-z-up" icon="north"></gl-button>
                                      <gl-button quiet data-axis="z" data-action="jog-z-home" icon="home"></gl-button>
                                      <gl-button quiet data-axis="z" data-action="jog-z-down" icon="south"></gl-button>
                                  </gl-stack>`
                                : nothing}
                            <gl-stack spacing="2" class="inputs" flex="1">
                                ${this._renderAxisInput({
                                    label: "X",
                                    name: "x",
                                    val: x ?? 0,
                                    min: 0,
                                    max: 500,
                                    step: 0.01,
                                    unit: "mm",
                                })}
                                ${this._renderAxisInput({
                                    label: "Y",
                                    name: "y",
                                    val: y ?? 0,
                                    min: 0,
                                    max: 500,
                                    step: 0.01,
                                    unit: "mm",
                                })}
                                ${this.enableZ
                                    ? this._renderAxisInput({
                                          label: "Z",
                                          name: "z",
                                          val: z ?? 0,
                                          min: 0,
                                          max: 100,
                                          step: 0.01,
                                          unit: "mm",
                                      })
                                    : nothing}
                            </gl-stack>
                        </gl-stack>
                        <gl-stack class="step" horizontal align-items="center" spacing="3">
                            <gl-menu horizontal selected=${this.jogStep} @change=${this._handleStepChange}>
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
            case "jog-z-home":
                return await this._homeZ();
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

    private async _homeZ() {
        await dogfoodStore.get().preflightJogSafeZ();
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

        this.dispatchEvent(new JogEvent(this.which));

        if (this.enableZ && isNumber(z)) {
            await dogfoodStore.get().preflightJogXYZ(this.which, [x, y, z]);
        } else {
            await dogfoodStore.get().preflightJogXY(this.which, [x, y]);
        }
    }
}

export class JogEvent extends Event {
    constructor(public which: PreflightJoggerName) {
        super("--jog", { bubbles: true, composed: true });
    }
}
