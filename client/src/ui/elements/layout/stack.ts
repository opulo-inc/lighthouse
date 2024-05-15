/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, customElement, html, property } from "@glimmer/base/lit";
import { applyStyleMap } from "@glimmer/base/lit/style-map";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";

@customElement("gl-stack")
export class GlStack extends LitElement {
    static override styles = [
        spacingStyles,
        css`
            :host {
                box-sizing: border-box;
                flex-direction: column;
                display: flex;

                flex-grow: var(--grow);
                flex-shrink: var(--shrink);
                flex-wrap: var(--wrap);
                justify-content: var(--justify-content);
                align-content: var(--align-content);
                align-items: var(--align-items);
                align-self: var(--align-self);
                gap: var(--spacing);
            }

            :host([reverse]) {
                flex-direction: column-reverse;
            }
            :host([horizontal]) {
                flex-direction: row;
            }
            :host([horizontal][reverse]) {
                flex-direction: row-reverse;
            }
        `,
    ];

    @property({ type: Boolean, reflect: true })
    horizontal?: boolean = false;

    @property({ type: Boolean, reflect: true })
    reverse?: boolean = false;

    @property({ type: String, reflect: true })
    wrap?: "nowrap" | "wrap" | "wrap-reverse" | "";

    @property({ attribute: "justify-content", type: String, reflect: true })
    justifyContent?:
        | "flex-start"
        | "flex-end"
        | "center"
        | "space-between"
        | "space-around"
        | "space-evenly"
        | "start"
        | "end"
        | "left"
        | "right"
        | "";

    @property({ attribute: "align-content", type: String, reflect: true })
    alignContent?:
        | "flex-start"
        | "flex-end"
        | "center"
        | "space-between"
        | "space-around"
        | "space-evenly"
        | "stretch"
        | "start"
        | "end"
        | "baseline"
        | "";

    @property({ attribute: "align-items", type: String, reflect: true })
    alignItems?:
        | "stretch"
        | "flex-start"
        | "flex-end"
        | "center"
        | "baseline"
        | "start"
        | "end"
        | "self-start"
        | "self-end"
        | "";

    @property({ attribute: "align-self", type: String, reflect: true })
    alignSelf?: "auto" | "flex-start" | "flex-end" | "center" | "baseline" | "stretch" | "";

    @property({ attribute: "grow", type: Number, reflect: true })
    grow?: number;

    @property({ attribute: "shrink", type: Number, reflect: true })
    shrink?: number;

    @property({ type: String, reflect: true })
    spacing: Spacing = "5";

    override render() {
        applyStyleMap(this, {
            "--grow": this.grow ?? "initial",
            "--shrink": this.shrink ?? "initial",
            "--wrap": this.wrap ?? "initial",
            "--justify-content": this.justifyContent ?? "initial",
            "--align-content": this.alignContent ?? "initial",
            "--align-items": this.alignItems ?? "initial",
            "--align-self": this.alignSelf ?? "initial",
        });
        return html`<slot></slot>`;
    }

    override attributeChangedCallback(name: string, _old: string | null, value: string | null): void {
        super.attributeChangedCallback(name, _old, value);
    }
}
