/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsWatchable, LitElement, attribute, booleanAttribute, element, html, watch } from "@glimmer/base/lit";
import styles from "./icon.styles";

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
@element
export class GlIcon extends IsWatchable(LitElement) {
    static override styles = [styles];

    /**
     * Controls the underlying Grade of the icon font. High emphasis makes the
     * icon thicker, low emphasis makes it thinner.
     */
    @attribute()
    emphasis: "" | "normal" | "low" | "high" | null = null;

    /**
     * Determines whether the icon is filled or not.
     */
    @booleanAttribute()
    fill: boolean = false;

    /**
     * Controls the underlying Optical Size of the icon font.
     *
     * Optical Sizes range from 20dp to 48dp.
     *
     * For the image to look the same at different sizes, the stroke weight (thickness)
     * changes as the icon size scales. Optical Size offers a way to automatically
     * adjust the stroke weight when you increase or decrease the symbol size.
     */
    @attribute()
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
        | "xl"
        | null = null;

    /**
     * An alternate description to use for assistive devices. If omitted, the icon will be considered presentational and
     * ignored by assistive devices.
     */
    @attribute()
    label = "";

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

    @booleanAttribute()
    spin: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
