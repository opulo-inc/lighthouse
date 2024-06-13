/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/badge";
import "@glimmer/elements/button";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./status-bar";

export default {
    default: {
        render() {
            return html`<gl-status-bar>
                <div>text item</div>
                <div>text item</div>
                <gl-button action><gl-icon>info</gl-icon></gl-button>
                <gl-button slot="end" toggle variant="secondary"><gl-icon>emoji_objects</gl-icon></gl-button>
                <gl-button slot="end" action><gl-icon>help</gl-icon></gl-button>
                <gl-button slot="end" action><gl-icon>wifi</gl-icon></gl-button>
            </gl-status-bar>`;
        },
    },
} satisfies GalleryEntries;
