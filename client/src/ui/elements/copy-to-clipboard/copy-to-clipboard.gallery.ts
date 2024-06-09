/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "./copy-to-clipboard";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <p>
                    <code>.value</code>
                    <gl-copy-to-clipboard value="hello, world!"></gl-copy-to-clipboard>
                </p>
                <p>
                    <code id="copy-target">.target</code>
                    <gl-copy-to-clipboard target="copy-target"></gl-copy-to-clipboard>
                </p>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
