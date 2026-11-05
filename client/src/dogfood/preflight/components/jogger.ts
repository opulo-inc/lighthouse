/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, customElement, dotProperty, hold, html, ifDefined, nothing, property } from "@glimmer/lit";

import Formatters from "@glimmer/dogfood/common/formatters";
import { ButtonClickEvent, GlimmerElement, GlMenu, GlTextInput } from "@glimmer/elements";
import * as PromiseTracker from "@glimmer/rpc/promise-tracker";

import { SelectorController } from "@glimmer/common/yrsa";
import type { Vec2 } from "@glimmer/schema/glimmer.common.geometry.vec2";
import type { Vec3 } from "@glimmer/schema/glimmer.common.geometry.vec3";
import styles from "./jogger.styles";

export type { Vec2, Vec3 };
export type XYR = [Vec2, number];
const Axes = ["x", "y", "z", "r"] as const;
type Axis = (typeof Axes)[number];
type AxisValues = Record<Axis, number>;
const JogSteps = ["0.01", "0.1", "1", "5", "10", "20", "50"] as const;
const JogDegreeSteps = ["0.1", "0.5", "1", "5", "10", "45"] as const;

abstract class DfJoggerBase<PositionT extends Vec2 | Vec3 | XYR> extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    public name: string | null = null;

    @attribute()
    public label: string | null = null;

    @property({ type: String })
    public jogStep: string = "1";

    @property({ type: String })
    public jogDegreeStep: string = "1";

    public readonly jogSteps: readonly string[] = JogSteps;
    public readonly jogDegreeSteps: readonly string[] = JogDegreeSteps;
    public readonly axisInputOptions: AxisInputOptionsMap = DefaultAxisInputOptions;

    protected joggerController: JoggerController<PositionT> = new JoggerController(this);

    abstract handlePositionChanged(values: AxisValues): Promise<unknown>;
}

@customElement("df-jogger-xy")
export class DfJoggerXY extends DfJoggerBase<Vec2> {
    @dotProperty()
    position?: Vec2 | null;

    @dotProperty()
    adjustPosition!: (position: Vec2) => Promise<unknown>;

    protected override render() {
        const [x, y] = this.position ?? [0, 0];
        return this.joggerController.render({ x, y });
    }

    override async handlePositionChanged(values: AxisValues) {
        const { x, y } = values;
        return await this.adjustPosition([x, y]);
    }
}

@customElement("df-jogger-xyz")
export class DfJoggerXYZ extends DfJoggerBase<Vec3> {
    @dotProperty()
    position?: Vec3 | null;

    @dotProperty()
    adjustPosition!: (position: Vec3) => Promise<unknown>;

    protected override render() {
        const [x, y, z] = this.position ?? [0, 0, 0];
        return this.joggerController.render({ x, y, z });
    }

    override async handlePositionChanged(values: AxisValues) {
        const { x, y, z } = values;
        return await this.adjustPosition([x, y, z]);
    }
}

@customElement("df-jogger-dxyr")
export class DfJoggerDXYR extends DfJoggerBase<XYR> {
    @dotProperty()
    position?: XYR;

    @dotProperty()
    adjustPosition!: (position: XYR) => Promise<unknown>;

    public override readonly jogSteps: readonly string[] = ["0.01", "0.1", "1", "5", "10"];
    public override readonly axisInputOptions: AxisInputOptionsMap = {
        ...DefaultAxisInputOptions,
        x: {
            ...DefaultAxisInputOptions.x,
            min: -50,
            max: 50,
        },
        y: {
            ...DefaultAxisInputOptions.y,
            min: -50,
            max: 50,
        },
    };

    protected override render() {
        const [[x, y], r] = this.position ?? [[0, 0], 0];
        return this.joggerController.render({ x, y, r });
    }

    override async handlePositionChanged(values: AxisValues) {
        const { x, y, r } = values;
        return await this.adjustPosition([[x, y], r]);
    }
}

type Direction = -1 | 0 | 1;

class JoggerController<PositionT extends Vec2 | Vec3 | XYR> {
    pendingValues: AxisValues | null = null;

    private _form: HTMLFormElement | null = null;
    private _mutations: PromiseTracker.Tracker = PromiseTracker.create();

    constructor(public readonly host: DfJoggerBase<PositionT>) {
        new SelectorController(host, this._mutations.store.leaves.busy());
    }

    render(axes: Partial<Record<Axis, number | null>>) {
        const { displayName, isMoving } = this;
        const axisInputs = this.renderAxisInputs(axes);

        const xyButtons = this.renderXYButtons();
        const jogStepMenu = this.renderJogStepMenu();

        const zButtons = axes["z"] !== undefined ? this.renderZButtons() : nothing;
        const rButtons = axes["r"] !== undefined ? this.renderRButtons() : nothing;
        const jogDegreeStepMenu = axes["r"] !== undefined ? this.renderJogDegreeStepMenu() : nothing;

        return html`
            <gl-panel>
                <div slot="label">${displayName}</div>
                <gl-icon slot="icon">joystick</gl-icon>
                <gl-icon slot="actions" spin ?hidden=${!isMoving}></gl-icon>
                <gl-stack>
                    <form @submit=${this.handleFormSubmit} @change=${this.handleFormChange}>
                        <gl-stack spacing="5">
                            <gl-stack
                                horizontal
                                spacing="5"
                                align-items="flex-start"
                                @--button-click=${this.handleStepButtonClick}>
                                ${xyButtons} ${zButtons} ${rButtons}
                                <gl-stack spacing="2" class="inputs"> ${axisInputs} </gl-stack>
                            </gl-stack>
                            ${jogStepMenu} ${jogDegreeStepMenu}
                        </gl-stack>
                    </form>
                    <slot name="extras"></slot>
                </gl-stack>
            </gl-panel>
        `;
    }

    *renderAxisInputs(axes: Partial<Record<Axis, number | null>>) {
        for (const [axis, actual] of Object.entries(axes)) {
            yield this.renderAxisInput(axis as Axis, actual ?? 0);
        }
    }

    renderAxisInput(axis: Axis, actual: number) {
        const { label, min, max, step, unit, formatter } = this.axisInputOptions[axis];
        const { isMoving, pendingValues } = this;
        const pendingValue = pendingValues?.[axis];

        const target = this.isMoving ? (pendingValue ?? actual) : actual;

        const actual_ = formatter(actual);
        const target_ = formatter(target);

        const caption = actual_ != target_ ? actual : nothing;

        return html`<gl-field horizontal label=${label}>
            <gl-text-input
                name=${axis}
                type="number"
                .value=${hold(target_, !isMoving)}
                min=${min}
                max=${max}
                step=${step}>
                <span slot="prefix">${caption}</span>
                <span slot="suffix">${unit}</span>
            </gl-text-input>
        </gl-field>`;
    }

    renderJogStepMenu() {
        return html` <gl-stack class="step" horizontal align-items="center" spacing="3">
            <gl-menu horizontal selected=${this.host.jogStep} @change=${this.handleJobStepChange}>
                ${this.jogSteps.map((value) => html`<gl-menu-item value=${value}>${value}</gl-menu-item>`)}
            </gl-menu>
            <div class="step-unit">mm</div>
        </gl-stack>`;
    }

    renderJogDegreeStepMenu() {
        return html` <gl-stack class="step" horizontal align-items="center" spacing="3">
            <gl-menu horizontal selected=${this.host.jogDegreeStep} @change=${this.handleJobDegreeStepChange}>
                ${this.jogDegreeSteps.map((value) => html`<gl-menu-item value=${value}>${value}</gl-menu-item>`)}
            </gl-menu>
            <div class="step-unit">°</div>
        </gl-stack>`;
    }

    renderStepButton(axes: Partial<Record<Axis, Direction>>, icon: string, title: string) {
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

    get displayName(): string {
        return this.host.label || `Jog ${this.host.name ?? ""}`;
    }

    get isMoving(): boolean {
        return this._mutations.store.get().busy;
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

    get jogSteps(): readonly string[] {
        return this.host.jogSteps;
    }

    get jogDegreeStep(): number {
        return parseFloat(this.host.jogDegreeStep) ?? 0;
    }

    get jogDegreeSteps(): readonly string[] {
        return this.host.jogDegreeSteps;
    }

    get axisInputOptions(): AxisInputOptionsMap {
        return this.host.axisInputOptions;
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
        const step = name === "r" ? this.jogDegreeStep : this.jogStep;
        const delta = step * direction;

        const min = field.min ?? -Infinity;
        const max = field.max ?? +Infinity;

        let value = field.valueAsNumber;
        value += delta;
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
        this.host.jogStep = ((e.target as GlMenu)?.selected as string) ?? this.host.jogStep;
    };

    handleJobDegreeStepChange = (e: Event) => {
        e.stopPropagation();
        this.host.jogDegreeStep = ((e.target as GlMenu)?.selected as string) ?? this.host.jogDegreeStep;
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

        await this._mutations.track(this.host.handlePositionChanged(values));
    }
}

type AxisInputOptions = {
    min: number;
    max: number;
    step: number;
    unit: string;
    label: string;
    name: string;
    formatter: (value: number) => string;
};

type AxisInputOptionsMap = Record<Axis, AxisInputOptions>;

const DefaultAxisInputOptions: AxisInputOptionsMap = {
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
        name: "y",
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
