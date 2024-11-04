/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/field";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { GlCombobox } from "./combobox";

export default {
    default: {
        render() {
            const handleChange = (e: Event) => {
                const el = e.target as GlCombobox;
                console.log("changed", el.name, el.value);
            };

            return html`<gl-stack @change=${handleChange}>
                <gl-field label="Select-only">
                    <gl-combobox name="select-only">
                        <gl-menu-item value="orange">Orange</gl-menu-item>
                        <gl-menu-item value="red">Red</gl-menu-item>
                        <gl-menu-item value="blue" disabled>Blue</gl-menu-item>
                        <gl-menu-item value="green">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-field label="Select-only, value preset via attribute">
                    <gl-combobox name="select-only-attrib-value" value="blue">
                        <gl-menu-item value="orange">Orange</gl-menu-item>
                        <gl-menu-item value="red">Red</gl-menu-item>
                        <gl-menu-item value="blue">Blue</gl-menu-item>
                        <gl-menu-item value="green">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-field label="Select-only, value preset via property">
                    <gl-combobox name="select-only-prop-value" .value=${"blue"}>
                        <gl-menu-item value="orange">Orange</gl-menu-item>
                        <gl-menu-item value="red">Red</gl-menu-item>
                        <gl-menu-item value="blue">Blue</gl-menu-item>
                        <gl-menu-item value="green">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-field label="Select-only, numeric values">
                    <gl-combobox name="select-only-numeric" .value=${"2"}>
                        <gl-menu-item value="0">Orange</gl-menu-item>
                        <gl-menu-item value="1">Red</gl-menu-item>
                        <gl-menu-item value="2">Blue</gl-menu-item>
                        <gl-menu-item value="3">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-field label="Select-only, generated options">
                    <gl-combobox name="select-only-generated" .value=${"1"}>
                        ${Object.entries({ 0: "Auto Exposure", 1: "Manual Exposure" }).map(
                            ([k, v]) => html`<gl-menu-item value="${k}">${v}</gl-menu-item>`,
                        )}
                    </gl-combobox>
                </gl-field>
                <gl-field label="Select-only (required)">
                    <gl-combobox name="select-only-required" required>
                        <gl-menu-item value="orange" text="Orange">Orange</gl-menu-item>
                        <gl-menu-item value="red" text="Red">Red</gl-menu-item>
                        <gl-menu-item value="blue" text="Blue" disabled>Blue</gl-menu-item>
                        <gl-menu-item value="green" text="Green">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-field label="Freeform">
                    <gl-combobox name="freeform" freeform>
                        <gl-menu-item value="orange" text="Orange">Orange</gl-menu-item>
                        <gl-menu-item value="red" text="Red">Red</gl-menu-item>
                        <gl-menu-item value="blue" text="Blue">Blue</gl-menu-item>
                        <gl-menu-item value="green" text="Green">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-field label="Freeform (required)">
                    <gl-combobox name="freeform-required" required freeform>
                        <gl-menu-item value="orange" text="Orange">Orange</gl-menu-item>
                        <gl-menu-item value="red" text="Red">Red</gl-menu-item>
                        <gl-menu-item value="blue" text="Blue">Blue</gl-menu-item>
                        <gl-menu-item value="green" text="Green">Green</gl-menu-item>
                    </gl-combobox>
                </gl-field>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
