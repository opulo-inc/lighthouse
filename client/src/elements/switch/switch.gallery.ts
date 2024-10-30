/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/layout";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./switch";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gl-switch label="Example"></gl-switch>
                <gl-switch checked label="Example"></gl-switch>
                <gl-switch disabled label="Example"></gl-switch>
                <gl-switch disabled checked label="Example"></gl-switch>
                <gl-switch checked></gl-switch>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
