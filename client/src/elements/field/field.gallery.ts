/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../range";
import "../text-input";
import "./field";

export default {
    default: {
        render() {
            return html`<form @submit=${(e: Event) => e.preventDefault()}>
                <gl-stack style="max-width: var(--size-container-4);">
                    <gl-field label="Native input" caption="Field caption">
                        <input type="text" name="name" value="Field value" required />
                    </gl-field>
                    <gl-field label="Text field" caption="Field caption">
                        <gl-text-input name="name" value="Field value"></gl-text-input>
                    </gl-field>
                    <gl-field label="Required field" caption="Field caption">
                        <gl-text-input name="name" value="Field value" required></gl-text-input>
                    </gl-field>
                    <gl-field label="With label add-ons">
                        <gl-icon slot="label-addons">info</gl-icon>
                        <gl-icon slot="label-addons">help</gl-icon>
                        <gl-text-input name="name"></gl-text-input>
                    </gl-field>
                    <gl-field label="Invalid" caption="Field caption" validation-message="This is invalid!">
                        <gl-text-input name="name" required invalid></gl-text-input>
                    </gl-field>
                    <!-- horizontal -->
                    <gl-field label="Horizontal" horizontal>
                        <gl-icon slot="label-addons">info</gl-icon>
                        <gl-text-input name="horizontal"></gl-text-input>
                    </gl-field>
                    <!-- groups -->
                    <gl-field label="Input with button">
                        <gl-text-input name="port" value="/dev/tty1"> </gl-text-input>
                        <gl-button name="connect" type="submit">Connect</gl-button>
                    </gl-field>
                    <gl-field label="Input with button">
                        <gl-button name="connect" type="submit">Connect</gl-button>
                        <gl-text-input name="port" value="/dev/tty1"> </gl-text-input>
                    </gl-field>
                    <gl-field label="Input with combined button" control-layout="combined">
                        <gl-text-input name="port" value="/dev/tty1"></gl-text-input>
                        <gl-button name="connect" type="submit">Connect</gl-button>
                    </gl-field>
                    <gl-field label="Input with combined button" control-layout="combined">
                        <gl-button name="connect" type="submit">Connect</gl-button>
                        <gl-text-input name="port" value="/dev/tty1"></gl-text-input>
                    </gl-field>
                    <gl-field label="Grouped">
                        <gl-text-input name="x" type="number" required value="1"></gl-text-input>
                        <gl-text-input name="y" type="number" required></gl-text-input>
                        <gl-text-input name="z" type="number" required value="3"></gl-text-input>
                    </gl-field>
                    <gl-field label="Grouped with labels">
                        <label for="x">X</label>
                        <gl-text-input name="x" type="number" required value="1"></gl-text-input>
                        <label for="x">Y</label>
                        <gl-text-input name="y" type="number" required></gl-text-input>
                        <label for="x">Z</label>
                        <gl-text-input name="z" type="number" required value="3"></gl-text-input>
                    </gl-field>
                    <gl-field label="Grouped with internal labels">
                        <gl-text-input name="x" type="number" required value="1">
                            <label for="x" slot="prefix">X</label>
                        </gl-text-input>
                        <gl-text-input name="y" type="number" required>
                            <label for="y" slot="prefix">Y</label>
                        </gl-text-input>
                        <gl-text-input name="z" type="number" required value="3">
                            <label for="z" slot="prefix">Z</label>
                        </gl-text-input>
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
                        <gl-slider name="slider"></gl-slider>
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
