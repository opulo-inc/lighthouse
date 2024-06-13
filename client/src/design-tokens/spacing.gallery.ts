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

            const spacingDiv = html`<div
                style="width: var(--size); height: var(--size); background: var(--color-purple-600);"></div>`;

            return renderGalleryTable("Spacing", [
                renderGalleryRow(computedStyle, "--gl-spacing-0", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-1", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-2", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-3", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-4", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-5", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-6", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-7", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-8", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-9", "--size", spacingDiv),
                renderGalleryRow(computedStyle, "--gl-spacing-10", "--size", spacingDiv),
            ]);
        },
    },
} satisfies GalleryEntries;
