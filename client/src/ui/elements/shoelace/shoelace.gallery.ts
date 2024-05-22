/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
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
                    <sl-switch>Example switch</sl-switch>
                    <sl-switch checked>Example switch</sl-switch>
                    <sl-range label="Example range"></sl-range>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
