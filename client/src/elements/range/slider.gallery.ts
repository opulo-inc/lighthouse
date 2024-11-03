/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/layout";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./slider";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gl-field label="Example">
                    <gl-slider name="range" value="25"></gl-slider>
                </gl-field>
                <gl-field label="Fill-start">
                    <gl-slider name="range" fill-start="50"></gl-slider>
                </gl-field>
                <gl-field label="No fill">
                    <gl-slider name="range" no-fill value="50"></gl-slider>
                </gl-field>
                <gl-field label="Ticks">
                    <gl-slider name="range" tick-step="10"></gl-slider>
                </gl-field>
                <gl-field label="Disabled">
                    <gl-slider name="range" disabled value="50"></gl-slider>
                </gl-field>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
