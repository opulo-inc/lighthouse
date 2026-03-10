/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { css, dotProperty, element, html, nothing } from "@glimmer/lit";
import type { CapturedException } from "@glimmer/schema/loglady.exception_capture";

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
    error: CapturedException | null | undefined;

    protected override render() {
        let { label, error } = this;
        if (!error && !label) {
            return nothing;
        }

        if (!label && error) {
            label = error.string ? `${error.type}: ${error.string}` : `${error.type}`;
        }

        return html`<gl-message part="message" variant="danger">
                <gl-stack horizontal align-items="center" spacing="5" justify-content="space-between">
                    <span>${label}</span>
                    <gl-button
                        action
                        icon="more_horiz"
                        invoke-action="open"
                        invoke-target="dialog"
                        ?hidden=${!error}></gl-button>
                </gl-stack>
            </gl-message>
            <gl-dialog part="dialog" id="dialog" label="Error details" size="large" dismissable>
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
    label: string | null | undefined;

    @dotProperty()
    error: CapturedException | null | undefined;

    protected override render() {
        const { error } = this;
        if (!error) {
            return nothing;
        }

        const { string: str, type, notes, stack } = error;

        const label = this.label || str ? `${type}: ${str}` : `${type}`;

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
