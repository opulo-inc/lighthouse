/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { renderGalleryRow, renderGalleryTable } from "./_helpers";

export default {
    default: {
        render({ host }) {
            const computedStyle = getComputedStyle(host);

            const radiusDiv = html`<div
                style="width: 64px; height: 48px; background: var(--color-purple-600); border: 1px solid transparent; border-radius: var(--radius);"></div>`;

            return renderGalleryTable("Border radius", [
                renderGalleryRow(computedStyle, "--gl-radius-none", "--radius", radiusDiv),
                renderGalleryRow(computedStyle, "--gl-radius-s", "--radius", radiusDiv),
                renderGalleryRow(computedStyle, "--gl-radius-m", "--radius", radiusDiv),
                renderGalleryRow(computedStyle, "--gl-radius-l", "--radius", radiusDiv),
                renderGalleryRow(computedStyle, "--gl-radius-xl", "--radius", radiusDiv),
                renderGalleryRow(computedStyle, "--gl-radius-circle", "--radius", radiusDiv),
                renderGalleryRow(computedStyle, "--gl-radius-pill", "--radius", radiusDiv),
            ]);
        },
    },
} satisfies GalleryEntries;
