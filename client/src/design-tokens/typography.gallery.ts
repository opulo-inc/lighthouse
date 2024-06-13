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

            const lineHeightP = html`<p>
                Beyond the shadow<br />you settle for<br />there is a miracle<br />Illuminated
            </p>`;

            const tables = [
                renderGalleryTable("Family", [
                    renderGalleryRow(computedStyle, "--gl-font-sans", "font-family", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-serif", "font-family", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-mono", "font-family", "Example text"),
                ]),
                renderGalleryTable("Size", [
                    renderGalleryRow(computedStyle, "--gl-font-size-2xs", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-xs", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-s", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-m", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-l", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-2xl", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-3xl", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-size-4xl", "font-size", "Example text"),
                ]),
                renderGalleryTable("Weight", [
                    renderGalleryRow(computedStyle, "--gl-font-weight-light", "font-weight", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-weight-normal", "font-weight", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-weight-semibold", "font-weight", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-font-weight-bold", "font-weight", "Example text"),
                ]),
                renderGalleryTable("Line height", [
                    renderGalleryRow(computedStyle, "--gl-line-height-xs", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--gl-line-height-s", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--gl-line-height-m", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--gl-line-height-l", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--gl-line-height-xl", "line-height", lineHeightP),
                ]),
                renderGalleryTable("Letter spacing", [
                    renderGalleryRow(computedStyle, "--gl-letter-spacing-xs", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-letter-spacing-s", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-letter-spacing-m", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-letter-spacing-l", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--gl-letter-spacing-xl", "letter-spacing", "Example text"),
                ]),
            ];

            return html`${tables}`;
        },
    },
} satisfies GalleryEntries;
