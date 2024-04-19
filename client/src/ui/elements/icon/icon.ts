/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";
import { watch } from "../../../base/lit/watch";

/**
 * Material Symbols icon element.
 *
 * See https://fonts.google.com/icons for the full list of icons.
 *
 * Examples:
 *
 *   <gl-icon emphasis="low">favorite</gl-icon>
 *   <gl-icon label="settings">favorite</gl-icon>
 *   <gl-icon emphasis="high">favorite</gl-icon>
 *   <gl-icon fill>favorite</gl-icon>
 *   <gl-icon optical-size="s">favorite</gl-icon>
 *   <gl-icon optical-size="m">favorite</gl-icon>
 *   <gl-icon optical-size="l">favorite</gl-icon>
 *   <gl-icon optical-size="xl">favorite</gl-icon>
 *
 */
@customElement("gl-icon")
export class GlIcon extends LitElement {
    static override styles = [
        css`
            :host {
                display: inline-block;
                box-sizing: content-box;
                font-family: "Material Symbols Outlined";
                font-weight: normal;
                font-style: normal;
                font-size: inherit;
                line-height: 1;
                letter-spacing: normal;
                text-transform: none;
                white-space: nowrap;
                word-wrap: normal;
                direction: ltr;
                -webkit-font-feature-settings: "liga";
                -moz-font-feature-settings: "liga";
                font-feature-settings: "liga";
                -webkit-font-smoothing: antialiased;
                user-select: none;
                color: inherit;
                width: 1em;
                height: 1em;
                --font-opsz: 24;
                --font-grad: 0;
                --font-fill: 0;
                font-variation-settings:
                    "opsz" var(--font-opsz),
                    "GRAD" var(--font-grad),
                    "FILL" var(--font-fill);
            }

            :host([emphasis="low"]) {
                --font-grad: -25;
            }

            :host([emphasis="high"]) {
                --font-grad: 200;
            }

            :host([fill]) {
                --font-fill: 1;
            }

            :host([optical-size="20dp"]),
            :host([optical-size="small"]),
            :host([optical-size="s"]) {
                --font-opsz: 20;
            }
            :host([optical-size="24dp"]),
            :host([optical-size="normal"]),
            :host([optical-size="medium"]),
            :host([optical-size="default"]),
            :host([optical-size="m"]) {
                --font-opsz: 24;
            }
            :host([optical-size="40dp"]),
            :host([optical-size="large"]),
            :host([optical-size="l"]) {
                --font-opsz: 40;
            }
            :host([optical-size="48dp"]),
            :host([optical-size="extra large"]),
            :host([optical-size="extra-large"]),
            :host([optical-size="xl"]) {
                --font-opsz: 48;
            }
        `,
    ];

    /**
     * Controls the underlying Grade of the icon font. High emphasis makes the
     * icon thicker, low emphasis makes it thinner.
     */
    @property({ reflect: true }) emphasis: "" | "normal" | "low" | "high" = "";

    /**
     * Determines whether the icon is filled or not.
     */
    @property({ reflect: true, type: Boolean }) fill: boolean = false;

    /**
     * Controls the underlying Optical Size of the icon font.
     *
     * Optical Sizes range from 20dp to 48dp.
     *
     * For the image to look the same at different sizes, the stroke weight (thickness)
     * changes as the icon size scales. Optical Size offers a way to automatically
     * adjust the stroke weight when you increase or decrease the symbol size.
     */
    @property({ reflect: true, attribute: "optical-size" })
    opticalSize: // 20dp and small are the same.
    | "20dp"
        | "small"
        | "s"
        // Unset, normal, 24dp, default, medium are the same.
        | "24dp"
        | "normal"
        | "default"
        | "medium"
        | "m"
        | ""
        // 40dp, large are the same.
        | "40dp"
        | "large"
        | "l"
        // 48dp, extra large, extra-large are the same.
        | "48dp"
        | "extra large"
        | "extra-large"
        | "xl" = "";

    /**
     * An alternate description to use for assistive devices. If omitted, the icon will be considered presentational and
     * ignored by assistive devices.
     */
    @property() label = "";

    @watch("label")
    handleLabelChange() {
        if (this.label) {
            this.setAttribute("role", "img");
            this.setAttribute("aria-label", this.label);
            this.removeAttribute("aria-hidden");
        } else {
            this.removeAttribute("role");
            this.removeAttribute("aria-label");
            this.setAttribute("aria-hidden", "true");
        }
    }

    override render() {
        return html`<slot></slot>`;
    }
}
