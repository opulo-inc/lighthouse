/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../../gallery";
import "../badge";
import "../button";
import "./status-bar";

export default {
    default: {
        render() {
            return html`<gl-status-bar>
                <div>text item</div>
                <div>text item</div>
                <gl-button action variant="ghost"><gl-icon>info</gl-icon></gl-button>
                <gl-button slot="end" toggle variant="secondary"><gl-icon>emoji_objects</gl-icon></gl-button>
                <gl-button slot="end" action variant="ghost"><gl-icon>help</gl-icon></gl-button>
                <gl-button slot="end" action variant="ghost"><gl-icon>wifi</gl-icon></gl-button>
            </gl-status-bar>`;
        },
    },
} satisfies GalleryEntries;
