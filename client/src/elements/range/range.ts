/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    IsFormAssociated,
    SlotPresenceController,
    attribute,
    booleanAttribute,
    classMap,
    createRef,
    element,
    eventOptions,
    getFormValue,
    html,
    nothing,
    numberAttribute,
    ref,
    state,
    styleMap,
    updateFormValue,
    type FormRestoreReason,
    type Ref,
} from "@glimmer/lit";
import { renderFieldLabel } from "../text-field/helpers";
import styles from "./range.styles";

@element
export class GlRange extends IsFormAssociated(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    override role = "slider";

    /* Properties and methods compatible with input/range elements */

    @booleanAttribute()
    override autofocus = false;

    override tabIndex: number = 0;

    @booleanAttribute()
    required: boolean = false;

    @numberAttribute()
    min: number = 0;

    @numberAttribute()
    max: number = 100;

    @numberAttribute()
    step: number = 1;

    @numberAttribute()
    fillStart: number = 0;

    @booleanAttribute()
    noFill: boolean = false;

    @numberAttribute()
    tickStep: number = 0;

    @numberAttribute()
    defaultValue: number = 0;

    @state()
    _value: number = 0;

    private _clampValue(value: number | null): number {
        return Math.min(this.max, Math.max(this.min, value ?? 0));
    }

    private _quantizeValue(value: number | null): number {
        return Math.round((value ?? 0) / this.step) * this.step;
    }

    @numberAttribute()
    set value(value: number | null) {
        value = this._quantizeValue(this._clampValue(value));

        if (value === this._value) {
            return;
        }

        this._value = value;
        this[updateFormValue]();
    }
    get value(): number {
        return this._value;
    }

    // disabled inherited from IsFormAssociated
    // name inherited from IsFormAssociated

    /* Additional properties */

    @attribute()
    label?: string | undefined;

    @attribute()
    requiredIndicator?: string;

    /* Form-related internals */

    override [getFormValue]() {
        return `${this.value}`;
    }

    override formResetCallback() {
        this.value = this.defaultValue ?? null;
    }

    override formStateRestoreCallback(state: string | null, reason: FormRestoreReason): void {
        this.value = state ? parseFloat(state) : null;
    }

    /* Element callbacks */
    override connectedCallback(): void {
        super.connectedCallback();
        this.listen("click", this._handleClick);
        this.listen("keydown", this._handleKeyDown);
    }

    private _handleClick() {
        this.focus();
    }

    /* Render & inner events */

    private _slots = new SlotPresenceController(this, "label-suffix");

    private _control: Ref<HTMLElement> = createRef();
    private _handlePositioning: Ref<HTMLElement> = createRef();
    private _handle: Ref<HTMLElement> = createRef();

    private _handleOffsetFromValue(value?: number) {
        value ??= this.value;
        return (value - this.min) / (this.max - this.min);
    }

    private _valueFromHandleOffset(offset: number) {
        return this.min + offset * (this.max - this.min);
    }

    private _handleOffsetFromMousePosition(clientX: number) {
        const ref = this._handlePositioning.value;
        if (!ref) {
            return 0;
        }

        const { left, width } = ref.getBoundingClientRect();
        return (clientX - left) / width;
    }

    private _calculateFillOffsets(handleOffset: number): [number, number] {
        const fillStart = this._handleOffsetFromValue(this._quantizeValue(this._clampValue(this.fillStart)));
        const fillEnd = handleOffset;

        if (fillEnd < fillStart) {
            return [fillEnd, fillStart];
        } else {
            return [fillStart, fillEnd];
        }
    }

    private *_renderTicks() {
        if (!this.tickStep) {
            yield nothing;
            return;
        }

        const numTicks = Math.floor((this.max - this.min) / this.tickStep) + 1;
        for (let n = 0; n < numTicks; n++) {
            yield html`<div></div>`;
        }
    }

    override render() {
        const label = renderFieldLabel(this, this._slots);

        const handleOffset = this._handleOffsetFromValue();
        const [fillStartOffset, fillEndOffset] = this._calculateFillOffsets(handleOffset);
        const ticks = this._renderTicks();

        return html`${label}
            <div
                ${ref(this._control)}
                part="control"
                class=${classMap({ dragging: this._dragging })}
                style=${styleMap({
                    "--handle-offset": _percent(handleOffset),
                    "--fill-start-offset": _percent(fillStartOffset),
                    "--fill-end-offset": _percent(fillEndOffset),
                })}
                @click=${this._handleControlClick}
                @pointerdown=${this._handlePointerDown}
                @pointerup=${this._handlePointerUp}
                @pointermove=${this._handlePointerMove}>
                <div part="ticks">${ticks}</div>
                <div part="track"></div>
                <div part="track-fill"></div>
                <div ${ref(this._handlePositioning)} part="handle-positioning">
                    <div ${ref(this._handle)} part="handle"></div>
                </div>
            </div>`;
    }

    private _dispatchChange() {
        this.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
    }

    private _dispatchInput() {
        this.dispatchEvent(new Event("input", { bubbles: false, composed: true }));
    }

    private _dragging = false;

    private _handleControlClick(e: MouseEvent & PointerEvent) {
        const control = this._control.value;

        if (this.disabled || !control) {
            return;
        }

        const offset = this._handleOffsetFromMousePosition(e.clientX);
        const value = this._valueFromHandleOffset(offset);
        this.value = value;
        this._dispatchInput();
        this._dispatchChange();
    }

    private _handlePointerDown(e: PointerEvent) {
        if (this.disabled) {
            return;
        }

        this._dragging = true;
        this._control.value?.setPointerCapture(e.pointerId);
    }

    private _handlePointerUp(e: PointerEvent) {
        this._dragging = false;
        this._control.value?.releasePointerCapture(e.pointerId);
    }

    @eventOptions({ passive: true })
    private _handlePointerMove(e: PointerEvent) {
        if (!this._dragging) {
            return;
        }

        const offset = this._handleOffsetFromMousePosition(e.clientX);
        const value = this._valueFromHandleOffset(offset);
        this.value = value;
        this._dispatchInput();
    }

    private _handleKeyDown(e: KeyboardEvent) {
        if (this.disabled) {
            return;
        }

        switch (e.key) {
            case "Enter":
                this._dispatchChange();
                this.form?.requestSubmit();
                break;
            case "ArrowLeft":
                this.value -= this.step;
                this._dispatchInput();
                this._dispatchChange();
                break;
            case "ArrowRight":
                this.value += this.step;
                this._dispatchInput();
                this._dispatchChange();
                break;
            default:
                break;
        }
    }
}

function _percent(val: number) {
    return `${val * 100}%`;
}
