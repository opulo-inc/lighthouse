/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "../icon";
import "../layout";
import "./elements";
import formControlsStyles from "./form-controls.styles";

export default {
    "form-controls": {
        render() {
            return html`
                <style>
                    ${formControlsStyles}
                </style>
                <gl-stack style="max-width: 500px;">
                    <sl-input label="Example input" value="Hello"></sl-input>
                    <sl-input label="Example input" value="Hello"><span slot="suffix">suffix</span></sl-input>
                    <sl-input class="horizontal" label="Horizontal input" value="Hello"
                        ><span slot="suffix">suffix</span></sl-input
                    >
                    <sl-input label="Example input" value="With icons!"
                        ><gl-icon slot="suffix" fill>electric_bolt</gl-icon></sl-input
                    >
                    <sl-input label="Example input" value="With icons!"
                        ><gl-icon slot="prefix" fill>electric_bolt</gl-icon></sl-input
                    >
                    <gl-stack horizontal>
                        <sl-button>Regular button</sl-button>
                        <sl-button><span>With Icon</span><gl-icon>refresh</gl-icon></sl-button>
                        <sl-button><gl-icon>refresh</gl-icon><span>With Icon</span></sl-button>
                        <sl-button><gl-icon>refresh</gl-icon></sl-button>
                    </gl-stack>
                    <gl-stack horizontal>
                        <sl-button-group>
                            <sl-button><gl-icon>skip_previous</gl-icon></sl-button>
                            <sl-button><gl-icon>fast_rewind</gl-icon></sl-button>
                            <sl-button><gl-icon>play_arrow</gl-icon></sl-button>
                            <sl-button><gl-icon>fast_forward</gl-icon></sl-button>
                            <sl-button><gl-icon>skip_next</gl-icon></sl-button>
                        </sl-button-group>
                        <sl-button-group>
                            <sl-button>A</sl-button>
                            <sl-button>B</sl-button>
                            <sl-button>C</sl-button>
                        </sl-button-group>
                    </gl-stack>
                    <div class="input-with-button">
                        <sl-input class="grow" name="port" label="Input with button" value="/dev/tty1"></sl-input>
                        <sl-button name="connect" variant="success" type="submit">Connect</sl-button>
                    </div>
                    <div class="input-with-button gapless">
                        <sl-input
                            class="grow"
                            name="port"
                            label="Input with gapless button"
                            value="/dev/tty1"></sl-input>
                        <sl-button name="connect" variant="primary" type="submit">Connect</sl-button>
                    </div>
                    <sl-input class="grow" name="port" label="Input with slotted button" value="/dev/tty1">
                        <sl-button slot="suffix">
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                    <sl-input class="grow" name="port" label="Input with slotted buttons" value="/dev/tty1">
                        <sl-button slot="suffix" variant="danger">
                            <gl-icon>cancel</gl-icon>
                        </sl-button>
                        <sl-button slot="suffix" variant="primary">
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                    <sl-switch>Example switch</sl-switch>
                    <sl-switch checked>Example switch</sl-switch>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
