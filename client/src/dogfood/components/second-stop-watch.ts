/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { attribute, element, numberAttribute } from "@glimmer/lit";
import { css, html, nothing } from "lit";

@element
export class GlSecondStopWatch extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                display: inline;
            }
        `,
    ];

    @numberAttribute()
    start: number = Date.now();

    @numberAttribute()
    digits: number = 0;

    @numberAttribute()
    interval: number = 1;

    @attribute()
    unit: string = "seconds";

    @numberAttribute()
    hideUntil: number | null = null;

    private _interval: ReturnType<Window["setInterval"]> | null = null;

    protected override render(): unknown {
        const now = Date.now();
        const delta = now - this.start;
        const seconds = delta / 1000;

        if (this.hideUntil !== null && seconds < this.hideUntil) {
            return nothing;
        }

        const secondsFormatted = seconds.toFixed(this.digits);

        return html`<span part="value">${secondsFormatted}</span> <span part="unit">${this.unit}</span>`;
    }

    override connectedCallback(): void {
        super.connectedCallback();
        this._interval = window.setInterval(() => this.requestUpdate(), this.interval * 1000);
    }

    override disconnectedCallback(): void {
        super.disconnectedCallback();
        if (this._interval !== null) {
            window.clearTimeout(this._interval);
            this._interval = null;
        }
    }
}
