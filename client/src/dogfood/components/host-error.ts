/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Error as RPCError } from "@glimmer/common/jsonrpc";
import { isString } from "@glimmer/common/types";
import { GlimmerElement } from "@glimmer/elements";
import { css, dotProperty, element, html, nothing } from "@glimmer/lit";
import type { CapturedException } from "@glimmer/schema/loglady.exception_capture";

export type ErrorLike = CapturedException | RPCError | string;

type NormalizedError =
    | { kind: "simple"; label: string }
    | { kind: "rpc"; label: string; rpc: RPCError }
    | { kind: "captured"; label: string; captured: CapturedException };

function normalizeError(error: ErrorLike, label?: string | null): NormalizedError {
    if (isString(error)) {
        return {
            kind: "simple",
            label: label ?? error,
        };
    }

    if ("code" in error) {
        return {
            kind: "rpc",
            label: label ?? error.message ?? "RPC Error",
            rpc: error,
        };
    }

    if ("type" in error) {
        return {
            kind: "captured",
            label: label ?? (error.string ? `${error.type}: ${error.string}` : `${error.type}`),
            captured: error,
        };
    }

    return {
        kind: "simple",
        label: "Unknown error",
    };
}

@element
export class GlHostError extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                max-width: var(--size-container-4);
            }

            [part="message"] {
                gl-button {
                    height: 1lh;
                }
            }
        `,
    ];

    @dotProperty()
    label: string | null | undefined;

    @dotProperty()
    error: ErrorLike | null | undefined;

    protected override render() {
        const rawError = this.error ?? this.label;

        if (!rawError) {
            return nothing;
        }

        const error = normalizeError(rawError, this.label);
        const hasDetails = error.kind !== "simple";

        return html`<gl-message part="message" variant="danger">
                <gl-stack horizontal align-items="center" spacing="5" justify-content="space-between">
                    <span>${error.label}</span>
                    <gl-button
                        action
                        icon="more_horiz"
                        invoke-action="open"
                        invoke-target="dialog"
                        ?hidden=${!hasDetails}></gl-button>
                </gl-stack>
            </gl-message>
            <gl-dialog
                part="dialog"
                id="dialog"
                label="Error details"
                size="large"
                dismissable
                @--dialog-dismiss=${(e: Event) => e.stopPropagation()}>
                <gl-host-error-details .error=${error}></gl-host-error-details>
            </gl-dialog>`;
    }
}

@element
export class GlHostErrorDetails extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            [part="frame"] {
                word-break: break-all;
            }
        `,
    ];

    @dotProperty()
    error: ErrorLike | null | undefined;

    protected override render() {
        const rawError = this.error;
        if (!rawError) {
            return nothing;
        }

        const error = normalizeError(rawError);

        const { kind, label } = error;

        if (kind === "simple") {
            // Shouldn't happen, but just in case.
            return nothing;
        }

        if (kind === "rpc") {
            const { rpc } = error;
            return html`<h2>${label}</h2>
                <p><strong>Code:</strong> ${rpc.code}</p>
                <p><strong>Message:</strong> ${rpc.message}</p>`;
        }

        console.log(error);

        const { notes, stack } = error.captured;

        const notesPart = notes
            ? html`<ul part="notes">
                  ${notes.map((note) => html`<li>${note}</li>`)}
              </ul>`
            : nothing;

        const stackFramesPart = stack?.frames.map(
            (frame) =>
                html`<gl-stack spacing="3" part="frame">
                    <gl-stack horizontal justify-content="space-between" align-items="baseline" padding="1">
                        <code>${frame.qualname}</code>
                        <gl-copy-to-clipboard title="Copy filename to clipboard"
                            >${frame.filename}:${frame.lineno}</gl-copy-to-clipboard
                        >
                    </gl-stack>
                    <gl-console-output part="frame">${frame.line?.trimStart()}</gl-console-output>
                </gl-stack>`,
        );

        const stackPart = stackFramesPart
            ? html`<h3>Stacktrace (most recent call last):</h3>
                  <gl-stack spacing="5" part="stack-frames">${stackFramesPart}</gl-stack> `
            : nothing;

        return html`<h2>${label}</h2>
            ${notesPart} ${stackPart} `;
    }
}
