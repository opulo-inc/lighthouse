/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    LitElement,
    applyStyleMap,
    attribute,
    booleanAttribute,
    css,
    element,
    html,
    numberAttribute,
} from "@glimmer/lit";
import { paddingStyles, type Padding } from "@glimmer/ui/design-tokens";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";

@element
export class GlStack extends LitElement {
    static override styles = [
        spacingStyles,
        paddingStyles,
        css`
            :host {
                box-sizing: border-box;
                display: flex;
                flex-flow: column var(--wrap, nowrap);
                flex-grow: var(--grow);
                flex-shrink: var(--shrink);
                gap: var(--spacing);
                place-content: var(--align-content, normal) var(--justify-content, normal);
                align-items: var(--align-items);
                align-self: var(--align-self);
                padding: var(--padding-inline) var(--padding-block);
                --padding-inline: 0;
                --padding-block: 0;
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

    @booleanAttribute()
    horizontal?: boolean = false;

    @booleanAttribute()
    reverse?: boolean = false;

    @attribute()
    wrap?: "nowrap" | "wrap" | "wrap-reverse" | "";

    @attribute()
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

    @attribute()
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

    @attribute()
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

    @attribute()
    alignSelf?: "auto" | "flex-start" | "flex-end" | "center" | "baseline" | "stretch" | "";

    @numberAttribute()
    grow?: number;

    @numberAttribute()
    shrink?: number;

    @attribute()
    spacing: Spacing = "5";

    @attribute()
    padding: Padding | null = "";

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
