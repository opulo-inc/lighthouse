/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../range";
import "../text-field";
import "./field";

export default {
    default: {
        render() {
            return html`<form @submit=${(e: Event) => e.preventDefault()}>
                <gl-stack style="max-width: 640px">
                    <gl-field label="Native input" caption="Field caption">
                        <input type="text" name="name" value="Field value" required />
                    </gl-field>
                    <gl-field label="Text field" caption="Field caption">
                        <gl-text-field name="name" value="Field value"></gl-text-field>
                    </gl-field>
                    <gl-field label="Required field" caption="Field caption">
                        <gl-text-field name="name" value="Field value" required></gl-text-field>
                    </gl-field>
                    <gl-field label="With label add-ons">
                        <gl-icon slot="label-addons">info</gl-icon>
                        <gl-icon slot="label-addons">help</gl-icon>
                        <gl-text-field name="name"></gl-text-field>
                    </gl-field>
                    <!-- horizontal -->
                    <gl-field label="Horizontal" horizontal>
                        <gl-icon slot="label-addons">info</gl-icon>
                        <gl-text-field name="horizontal"></gl-text-field>
                    </gl-field>
                    <!-- groups -->
                    <gl-field label="Input with button">
                        <gl-text-field name="port" value="/dev/tty1"> </gl-text-field>
                        <gl-button name="connect" type="submit">Connect</gl-button>
                    </gl-field>
                    <gl-field label="Input with button">
                        <gl-button name="connect" type="submit">Connect</gl-button>
                        <gl-text-field name="port" value="/dev/tty1"> </gl-text-field>
                    </gl-field>
                    <gl-field label="Input with combined button" control-layout="combined">
                        <gl-text-field name="port" value="/dev/tty1"></gl-text-field>
                        <gl-button name="connect" type="submit">Connect</gl-button>
                    </gl-field>
                    <gl-field label="Input with combined button" control-layout="combined">
                        <gl-button name="connect" type="submit">Connect</gl-button>
                        <gl-text-field name="port" value="/dev/tty1"></gl-text-field>
                    </gl-field>
                    <gl-field label="Grouped">
                        <gl-text-field name="x" type="number" required value="1"></gl-text-field>
                        <gl-text-field name="y" type="number" required></gl-text-field>
                        <gl-text-field name="z" type="number" required value="3"></gl-text-field>
                    </gl-field>
                    <gl-field label="Grouped with labels">
                        <label for="x">X</label>
                        <gl-text-field name="x" type="number" required value="1"></gl-text-field>
                        <label for="x">Y</label>
                        <gl-text-field name="y" type="number" required></gl-text-field>
                        <label for="x">Z</label>
                        <gl-text-field name="z" type="number" required value="3"></gl-text-field>
                    </gl-field>
                    <!-- combobox -->
                    <gl-field label="Combobox">
                        <gl-combobox>
                            <gl-menu-item value="a">Option A</gl-menu-item>
                            <gl-menu-item value="b">Option B</gl-menu-item>
                        </gl-combobox>
                    </gl-field>
                    <!-- sliders -->
                    <gl-field label="Slider" caption="0-100?">
                        <gl-range></gl-range>
                    </gl-field>
                    <!-- switches -->
                    <gl-field label="Example switch">
                        <gl-switch name="switch"></gl-switch>
                    </gl-field>
                    <gl-field label="Example switch">
                        <gl-switch name="switch" checked></gl-switch>
                    </gl-field>
                    <!-- buttons -->
                    <gl-button-group align="right">
                        <gl-button icon="refresh" variant="accent"></gl-button>
                        <gl-button type="reset" variant="secondary">Reset</gl-button>
                        <gl-button type="submit">Submit</gl-button>
                    </gl-button-group>
                </gl-stack>
            </form>`;
        },
    },
} satisfies GalleryEntries;
