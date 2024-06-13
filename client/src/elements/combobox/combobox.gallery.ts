/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "./combobox";
import type { GlCombobox } from "./combobox";

export default {
    default: {
        render() {
            const handleChange = (e: Event) => {
                const el = e.target as GlCombobox;
                console.log("changed", el.label, el.value);
            };

            return html`<gl-stack>
                <gl-combobox label="Select-only" @change=${handleChange}>
                    <gl-menu-item value="orange">Orange</gl-menu-item>
                    <gl-menu-item value="red">Red</gl-menu-item>
                    <gl-menu-item value="blue" disabled>Blue</gl-menu-item>
                    <gl-menu-item value="green">Green</gl-menu-item>
                </gl-combobox>
                <gl-combobox label="Select-only, value preset" value="blue" @change=${handleChange}>
                    <gl-menu-item value="orange">Orange</gl-menu-item>
                    <gl-menu-item value="red">Red</gl-menu-item>
                    <gl-menu-item value="blue">Blue</gl-menu-item>
                    <gl-menu-item value="green">Green</gl-menu-item>
                </gl-combobox>
                <gl-combobox label="Freeform" freeform @change=${handleChange}>
                    <gl-menu-item value="orange" text="Orange">Orange</gl-menu-item>
                    <gl-menu-item value="red" text="Red">Red</gl-menu-item>
                    <gl-menu-item value="blue" text="Blue">Blue</gl-menu-item>
                    <gl-menu-item value="green" text="Green">Green</gl-menu-item>
                </gl-combobox>
                <gl-combobox required label="Select-only (required)" @change=${handleChange}>
                    <gl-menu-item value="orange" text="Orange">Orange</gl-menu-item>
                    <gl-menu-item value="red" text="Red">Red</gl-menu-item>
                    <gl-menu-item value="blue" text="Blue" disabled>Blue</gl-menu-item>
                    <gl-menu-item value="green" text="Green">Green</gl-menu-item>
                </gl-combobox>
                <gl-combobox required label="Freeform (required)" freeform @change=${handleChange}>
                    <gl-menu-item value="orange" text="Orange">Orange</gl-menu-item>
                    <gl-menu-item value="red" text="Red">Red</gl-menu-item>
                    <gl-menu-item value="blue" text="Blue">Blue</gl-menu-item>
                    <gl-menu-item value="green" text="Green">Green</gl-menu-item>
                </gl-combobox>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
