/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/field";
import "@glimmer/elements/layout";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./switch";

export default {
    default: {
        render() {
            return html`<gl-stack style="max-width: var(--size-container-3);">
                <gl-field label="Switch">
                    <gl-switch name="switch"></gl-switch>
                </gl-field>
                <gl-field label="Checked">
                    <gl-switch name="switch" checked></gl-switch>
                </gl-field>
                <gl-field label="Disabled">
                    <gl-switch name="switch" disabled></gl-switch>
                </gl-field>
                <gl-field label="Disabled and checked">
                    <gl-switch name="switch" disabled checked></gl-switch>
                </gl-field>
                <gl-field label="Readonly">
                    <gl-switch name="switch" readonly></gl-switch>
                </gl-field>
                <gl-field label="Readonly checked">
                    <gl-switch name="switch" checked readonly></gl-switch>
                </gl-field>
                <gl-field label="With icon">
                    <gl-switch name="switch" checked-icon="check" checked></gl-switch>
                </gl-field>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
