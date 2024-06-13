/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/badge";
import "@glimmer/elements/button";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./title-bar";

export default {
    default: {
        render() {
            return html`<gl-title-bar>
                <div slot="title">Glimmer</div>
                <gl-button slot="start" action><gl-icon>arrow_back</gl-icon></gl-button>
                <gl-button slot="start" action><gl-icon>arrow_forward</gl-icon></gl-button>
                <gl-button slot="center" icon="search">search & actions</gl-button>
                <div>text item</div>
                <gl-button action variant="ghost"><gl-icon>info</gl-icon></gl-button>
                <gl-button slot="end" toggle variant="secondary"><gl-icon>emoji_objects</gl-icon></gl-button>
                <gl-button slot="end" action variant="ghost"><gl-icon>help</gl-icon></gl-button>
                <gl-button slot="end" action variant="ghost"><gl-icon>wifi</gl-icon></gl-button>
            </gl-title-bar>`;
        },
    },
} satisfies GalleryEntries;
