/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Formatters } from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/host-error";
import { html, ifDefined, nothing } from "@glimmer/lit";
import type { CapturedException } from "@glimmer/schema/loglady.exception_capture";

import type { Vec2 } from "@glimmer/schema/glimmer.common.geometry.vec2";
import type { Vec3 } from "@glimmer/schema/glimmer.common.geometry.vec3";
import styles from "./detail-list-builder.styles";

export { styles };

export type ErrorLike = {
    message: string;
    error?: CapturedException | null;
};

export class DetailsListBuilder {
    public section(label: string, ...contents: unknown[]) {
        return html`<h2>
            <span>${label}</span>
            ${contents}
        </h2>`;
    }

    public list(...contents: unknown[]) {
        return html`<gl-stack class="detail-list">${contents}</gl-stack>`;
    }

    public field = (label: string, contents: unknown, options?: { className?: string }) => {
        return html`
            <gl-field label=${label} horizontal class=${ifDefined(options?.className)}> ${contents} </gl-field>
        `;
    };

    public text = (value: unknown, options?: { suffix: string; className?: string }) => {
        return html`
            <gl-text-input
                value=${value ?? ""}
                readonly
                quiet
                class=${ifDefined(options?.className)}
                suffix=${ifDefined(options?.suffix)}></gl-text-input>
        `;
    };

    public degrees = (value: number | null | undefined) => {
        return this.text(value != null ? Formatters.degrees(value) : "-", { suffix: "°" });
    };

    private counter = 0;

    private nextId() {
        return `detail-list-${this.counter++}`;
    }

    public error = (value: ErrorLike | CapturedException | null | undefined) => {
        if (value == null) {
            return nothing;
        }

        /* TODO: This is complex enough to be a separate element. */
        if (!Object.hasOwn(value ?? {}, "error")) {
            const errorInfo = value as CapturedException;
            value = {
                message: errorInfo.string ?? "Unknown error",
                error: value as CapturedException | null | undefined,
            } as ErrorLike;
        } else {
            value = value as ErrorLike;
        }

        const id = this.nextId();

        return html`<gl-text-input value=${value.message} class="error" readonly quiet>
                <gl-button
                    action
                    variant="danger"
                    icon="more_horiz"
                    invoke-action="open"
                    invoke-target="${id}-dialog"></gl-button>
            </gl-text-input>
            <gl-dialog
                part="dialog"
                id="${id}-dialog"
                label="Error details"
                size="large"
                dismissable
                @--dialog-dismiss=${(e: Event) => e.stopPropagation()}>
                <gl-host-error-details .error=${value.error}></gl-host-error-details>
            </gl-dialog> `;
    };

    public mm(value: number | null | undefined) {
        return this.text(value != null ? Formatters.mm(value) : "-", { suffix: "mm" });
    }

    public xy = (xy: Vec2 | null) => {
        const [x, y] = xy ?? [null, null];
        return html`<label class="x">X</label>
            ${this.mm(x)}
            <label class="y">Y</label>
            ${this.mm(y)}`;
    };

    public xyz = (xyz: Vec3 | null) => {
        const [x, y, z] = xyz ?? [null, null, null];
        return html`<label class="x">X</label>
            ${this.mm(x)}
            <label class="y">Y</label>
            ${this.mm(y)}
            <label class="z">Z</label>
            ${this.mm(z)}`;
    };

    public xyzr = (xyz: Vec3 | null, r: number | null) => {
        const [x, y, z] = xyz ?? [null, null, null];
        return html`<label class="x">X</label>
            ${this.mm(x)}
            <label class="y">Y</label>
            ${this.mm(y)}
            <label class="z">Z</label>
            ${this.mm(z)}
            <label class="r">R</label>
            ${this.degrees(r)}`;
    };

    public xyr = (xy: Vec2 | null, r: number | null) => {
        const [x, y] = xy ?? [null, null];
        r = r ?? null;

        return html`
            <label class="x">X</label>
            ${this.mm(x)}
            <label class="y">Y</label>
            ${this.mm(y)}
            <label class="r">R</label>
            ${this.degrees(r)}
        `;
    };
}
