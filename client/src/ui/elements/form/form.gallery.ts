/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import "../button";
import type { GalleryEntries } from "../element-gallery";
import "../layout";
import "../shoelace";
import "../text-input";

export default {
    default: {
        render() {
            return html` <gl-stack style="max-width: 500px;">
                <gl-text-input label="Example input" value="Hello"></gl-text-input>
                <gl-text-input label="Required input" value="Hello" required>
                    <span slot="label-suffix">suffix</span>
                </gl-text-input>
                <gl-text-input class="horizontal" label="Horizontal input" value="Hello"></gl-text-input>
                <gl-text-input label="Example input" value="With icons!">
                    <gl-icon slot="suffix" fill>electric_bolt</gl-icon>
                </gl-text-input>
                <gl-text-input label="Example input" value="With icons!">
                    <gl-icon slot="prefix" fill>electric_bolt</gl-icon>
                </gl-text-input>
                <gl-stack horizontal>
                    <gl-button>Normal</gl-button>
                    <gl-button variant="accent">Accent</gl-button>
                    <gl-button variant="secondary">Secondary</gl-button>
                    <gl-button variant="negative">Negative</gl-button>
                    <gl-button icon="refresh"></gl-button>
                </gl-stack>
                <gl-stack horizontal>
                    <gl-button-group spacing="none">
                        <gl-button icon="skip_previous"></gl-button>
                        <gl-button icon="fast_rewind"></gl-button>
                        <gl-button icon="play_arrow"></gl-button>
                        <gl-button icon="fast_forward"></gl-button>
                        <gl-button icon="skip_next"></gl-button>
                    </gl-button-group>
                    <gl-button-group>
                        <gl-button>A</gl-button>
                        <gl-button>B</gl-button>
                        <gl-button>C</gl-button>
                    </gl-button-group>
                </gl-stack>
                <gl-button-group>
                    <gl-text-input name="port" label="Input with button" value="/dev/tty1"> </gl-text-input>
                    <gl-button name="connect" type="submit">Connect</gl-button>
                </gl-button-group>
                <gl-button-group spacing="none">
                    <gl-text-input name="port" label="Input with gapless button" value="/dev/tty1"></gl-text-input>
                    <gl-button name="connect" type="submit">Connect</gl-button>
                </gl-button-group>
                <gl-text-input name="port" label="Input with actions" value="/dev/tty1">
                    <gl-button action variant="normal" icon="settings"></gl-button>
                    <gl-button action variant="accent" icon="refresh"></gl-button>
                    <gl-button action variant="secondary" icon="edit"></gl-button>
                    <gl-button action variant="negative" icon="cancel"></gl-button>
                    <gl-button action disabled icon="cancel"></gl-button>
                </gl-text-input>
                <gl-text-input name="port" label="Input with toggles" value="/dev/tty1">
                    <gl-button name="case" toggle checked icon="match_case"></gl-button>
                    <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                    <gl-button name="search" disabled toggle icon="search"></gl-button>
                </gl-text-input>
                <sl-switch>Example switch</sl-switch>
                <sl-switch checked>Example switch</sl-switch>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
