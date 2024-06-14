/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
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
                    <sl-range label="Example range"></sl-range>
                    <sl-color-picker label="Color picker"></sl-color-picker>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
