/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./field-group";

export default {
    default: {
        render() {
            return html`<gl-stack style="max-width: 380px;">
                <gl-field-group>
                    <gl-text-field required name="dimensions.x" label="Length" type="number" value="1"></gl-text-field>
                    <span>x</span>
                    <gl-text-field required name="dimensions.y" label="Width" type="number" value=""></gl-text-field>
                    <span>x</span>
                    <gl-text-field required name="dimensions.z" label="Height" type="number" value="3"></gl-text-field>
                </gl-field-group>
                <gl-field-group label="Position">
                    <gl-text-field horizontal label="X" type="number" value="1"></gl-text-field>
                    <gl-text-field horizontal label="Y" type="number" value=""></gl-text-field>
                    <gl-text-field horizontal label="Z" type="number" value="3"></gl-text-field>
                </gl-field-group>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
