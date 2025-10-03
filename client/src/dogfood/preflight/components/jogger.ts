/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, customElement, dotProperty, html, ifDefined, live, nothing, property } from "@glimmer/lit";

import { degrees } from "@glimmer/common/math";
import Formatters from "@glimmer/dogfood/common/formatters";
import { ButtonClickEvent, GlimmerElement, GlMenu, GlTextInput } from "@glimmer/elements";
import type { Jogger, JoggerXY, JoggerXYR, JoggerXYZ } from "../common/jogger";
import styles from "./jogger.styles";

const Axes = ["x", "y", "z", "r"] as const;
type Axis = (typeof Axes)[number];
type AxisValues = Record<Axis, number>;
const JogSteps = ["0.01", "0.1", "1", "5", "10", "20", "50"] as const;
type JogStep = (typeof JogSteps)[number];

abstract class DfJoggerBase<JoggerT extends Jogger> extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @dotProperty()
    jogger?: JoggerT;

    @dotProperty()
    adjustPosition!: (position: JoggerT["position"]) => Promise<void>;

    @attribute()
    public name: string | null = null;

    @property({ type: String })
    public jogStep: JogStep = "1";

    protected joggerController: JoggerController<JoggerT> = new JoggerController(this);

    abstract handlePositionChanged(values: AxisValues): Promise<void>;
}

@customElement("df-jogger-xy")
export class DfJoggerXY extends DfJoggerBase<JoggerXY> {
    @dotProperty()
    override jogger?: JoggerXY;

    protected override render() {
        const [x, y] = this.jogger?.position || [0, 0];
        return this.joggerController.render({ x, y });
    }

    override async handlePositionChanged(values: AxisValues) {
        const { x, y } = values;
        return await this.adjustPosition([x, y]);
    }
}

@customElement("df-jogger-xyz")
export class DfJoggerXYZ extends DfJoggerBase<JoggerXYZ> {
    @dotProperty()
    override jogger?: JoggerXYZ;

    protected override render() {
        const [x, y, z] = this.jogger?.position || [0, 0, 0];
        return this.joggerController.render({ x, y, z });
    }

    override async handlePositionChanged(values: AxisValues) {
        const { x, y, z } = values;
        return await this.adjustPosition([x, y, z]);
    }
}

@customElement("df-jogger-xyr")
export class DfJoggerXYR extends DfJoggerBase<JoggerXYR> {
    @dotProperty()
    override jogger?: JoggerXYR;

    protected override render() {
        const [[x, y], r] = this.jogger?.position || [[0, 0], 0];
        // TODO: The host always encodes angles as radians, but adjustPosition accepts angle as degrees, which is gross.
        const r_ = degrees(r);
        return this.joggerController.render({ x, y, r: r_ });
    }

    override async handlePositionChanged(values: AxisValues) {
        const { x, y, r } = values;
        return await this.adjustPosition([[x, y], r]);
    }
}

type Direction = -1 | 0 | 1;

class JoggerController<Kind extends Jogger> {
    pendingValues: AxisValues | null = null;
    private _form: HTMLFormElement | null = null;
    private _pendingPromise: Promise<any> | null = null;

    constructor(public readonly host: DfJoggerBase<Kind>) {}

    render(axes: Partial<Record<Axis, number | null>>) {
        const axisInputs = this.renderAxisInputs(axes);

        const zButtons = axes["z"] !== undefined ? this.renderZButtons() : null;
        const rButtons = axes["r"] !== undefined ? this.renderRButtons() : null;

        return this.renderLayout(axisInputs, zButtons ?? rButtons ?? nothing);
    }

    renderLayout(axisInputs: unknown, zrButtons: unknown) {
        const { displayName, isMoving } = this;
        const xyButtons = this.renderXYButtons();
        const jogStepMenu = this.renderJogStepMenu();

        return html`
            <gl-panel>
                <div slot="title">Jog ${displayName}</div>
                <gl-icon slot="icon">joystick</gl-icon>
                <gl-button slot="actions" inert action loading variant="ghost" ?hidden=${!isMoving}></gl-button>
                <gl-stack>
                    <form @submit=${this.handleFormSubmit} @change=${this.handleFormChange}>
                        <gl-stack spacing="5">
                            <gl-stack
                                horizontal
                                spacing="5"
                                align-items="flex-start"
                                @--button-click=${this.handleStepButtonClick}>
                                ${xyButtons} ${zrButtons}
                                <gl-stack spacing="2" class="inputs"> ${axisInputs} </gl-stack>
                            </gl-stack>
                            ${jogStepMenu}
                        </gl-stack>
                    </form>
                    <slot name="extras"></slot>
                </gl-stack>
            </gl-panel>
        `;
    }

    *renderAxisInputs(axes: Partial<Record<Axis, number | null>>) {
        for (const [axis, actual] of Object.entries(axes)) {
            const completeOptions = {
                ...AxisInputOptions[axis as Axis],
                axis: axis as Axis,
                actual: actual ?? 0,
            };
            yield this.renderAxisInput(completeOptions);
        }
    }

    renderAxisInput(opts: {
        axis: Axis;
        label: string;
        actual: number;
        min: number;
        max: number;
        step: number;
        unit: string;
        formatter: (value: number) => string;
    }) {
        const actual = opts.actual;
        const target = this.isMovePending ? (this.pendingValues?.[opts.axis] ?? actual) : actual;

        const actual_ = opts.formatter(actual);
        const target_ = opts.formatter(target);

        const caption = actual_ != target_ ? actual : nothing;

        return html`<gl-field horizontal label=${opts.label}>
            <gl-text-input
                name=${opts.axis}
                type="number"
                .value=${live(target_)}
                min=${opts.min}
                max=${opts.max}
                step=${opts.step}>
                <span slot="prefix">${caption}</span>
                <span slot="suffix">${opts.unit}</span>
            </gl-text-input>
        </gl-field>`;
    }

    renderJogStepMenu() {
        return html` <gl-stack class="step" horizontal align-items="center" spacing="3">
            <gl-menu horizontal selected=${this.host.jogStep} @change=${this.handleJobStepChange}>
                ${JogSteps.map((value) => html`<gl-menu-item value=${value}>${value}</gl-menu-item>`)}
            </gl-menu>
            <div>mm</div>
        </gl-stack>`;
    }

    renderStepButton(axes: Partial<Record<Axis, Direction>>, icon: string, title: string) {
        // TODO: Having a `mapDataset` Lit directive would make this less repetitive, but as it stands we only have four possible axes so it's not that bad.
        return html`<gl-button
            quiet
            data-action="step"
            data-x=${ifDefined(axes["x"])}
            data-y=${ifDefined(axes["y"])}
            data-z=${ifDefined(axes["z"])}
            data-r=${ifDefined(axes["r"])}
            icon=${icon}
            title=${title}></gl-button>`;
    }

    renderXYButtons() {
        return html` <gl-stack spacing="2">
            <div class="xy-jog">
                ${this.renderStepButton({ x: -1, y: 1 }, "north_west", "move away and left")}
                ${this.renderStepButton({ x: 0, y: 1 }, "north", "move away")}
                ${this.renderStepButton({ x: 1, y: 1 }, "north_east", "move away and right")}
                ${this.renderStepButton({ x: -1, y: 0 }, "west", "move left")}
                <span></span>
                ${this.renderStepButton({ x: 1, y: 0 }, "east", "move right")}
                ${this.renderStepButton({ x: -1, y: -1 }, "south_west", "move towards and left")}
                ${this.renderStepButton({ x: 0, y: -1 }, "south", "move towards")}
                ${this.renderStepButton({ x: 1, y: -1 }, "south_east", "move towards and right")}
            </div>
        </gl-stack>`;
    }

    renderRButtons() {
        return html`<gl-stack spacing="2">
            ${this.renderStepButton({ r: 1 }, "rotate_left", "rotate counterclockwise")}
            <gl-button variant="ghost" disabled inert></gl-button>
            ${this.renderStepButton({ r: -1 }, "rotate_right", "rotate clockwise")}
        </gl-stack>`;
    }

    renderZButtons() {
        return html`<gl-stack spacing="2">
            ${this.renderStepButton({ z: 1 }, "step_out", "raise nozzle")}
            <gl-button variant="ghost" disabled inert></gl-button>
            ${this.renderStepButton({ z: -1 }, "step_into", "lower nozzle")}
        </gl-stack>`;
    }

    get jogger(): Kind | null {
        return this.host.jogger ?? null;
    }

    get displayName(): string {
        return this.host.name ?? this.jogger?.name ?? "";
    }

    get isMoving(): boolean {
        return this.jogger?.is_moving || this.isMovePending;
    }

    get isMovePending(): boolean {
        return !!this._pendingPromise;
    }

    get form(): HTMLFormElement {
        if (!this._form) {
            this._form = this.host.shadowRoot?.querySelector("form") ?? null;
        }
        if (!this._form) {
            throw new Error("no form element found");
        }
        return this._form;
    }

    get formValues(): AxisValues | null {
        const form = this.form;

        if (!form.checkValidity()) {
            return null;
        }

        return {
            x: (form["x"] as GlTextInput)?.valueAsNumber ?? 0,
            y: (form["y"] as GlTextInput)?.valueAsNumber ?? 0,
            z: (form["z"] as GlTextInput)?.valueAsNumber ?? 0,
            r: (form["r"] as GlTextInput)?.valueAsNumber ?? 0,
        };
    }

    get jogStep(): number {
        return parseFloat(this.host.jogStep) ?? 0;
    }

    getField(name: keyof AxisValues): GlTextInput {
        const field = this.form[name] as GlTextInput;
        if (!field) {
            throw new Error(`Field "${name}" not found in form.`);
        }
        return field;
    }

    stepField(name: keyof AxisValues, direction: Direction) {
        const field = this.getField(name);
        const step = this.jogStep * direction;
        const min = field.min ?? -Infinity;
        const max = field.max ?? +Infinity;

        let value = field.valueAsNumber;
        value += step;
        value = Math.max(Math.min(value, max), min);

        field.value = value.toFixed(2);
    }

    handleFormSubmit = (e: SubmitEvent) => {
        e.preventDefault();
    };

    handleFormChange = async (e: Event) => {
        await this.dispatchPositionChanged();
    };

    handleJobStepChange = (e: Event) => {
        e.stopPropagation();
        this.host.jogStep = ((e.target as GlMenu)?.selected as JogStep) ?? this.host.jogStep;
    };

    parseDirection(raw: string | undefined): -1 | 0 | 1 {
        return (parseFloat(raw ?? "0") ?? 0) as -1 | 0 | 1;
    }

    handleStepButtonClick = async ({ source: { dataset } }: ButtonClickEvent) => {
        if (dataset["action"] != "step") {
            return;
        }

        let changed = false;

        for (const axis of Axes) {
            const value = dataset[axis];
            if (value == null) {
                continue;
            }

            const direction = this.parseDirection(value);
            this.stepField(axis, direction);
            changed = true;
        }

        if (!changed) {
            return;
        }

        await this.dispatchPositionChanged();
    };

    async dispatchPositionChanged() {
        const values = this.formValues;
        if (!values) {
            return;
        }
        this.pendingValues = values;
        this.host.requestUpdate();

        const promise = this.host.handlePositionChanged(values);
        await this.trackPromise(promise);
        this.host.requestUpdate();
    }

    async trackPromise(pending: Promise<unknown>) {
        this._pendingPromise = pending;
        await pending.finally(() => {
            if (this._pendingPromise == pending) {
                this._pendingPromise = null;
                this.host.requestUpdate();
            }
        });
    }
}

const AxisInputOptions = {
    x: {
        min: 0,
        max: 500,
        step: 0.01,
        unit: "mm",
        label: "X",
        name: "x",
        formatter: Formatters.mm,
    },
    y: {
        min: 0,
        max: 500,
        step: 0.01,
        unit: "mm",
        label: "Y",
        name: "x",
        formatter: Formatters.mm,
    },
    z: {
        min: 0,
        max: 100,
        step: 0.01,
        unit: "mm",
        label: "Z",
        name: "x",
        formatter: Formatters.mm,
    },
    r: {
        min: -360,
        max: 360,
        step: 0.01,
        unit: "°",
        label: "R",
        name: "r",
        formatter: Formatters.degrees,
    },
};
