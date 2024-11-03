/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { fillerHtmlStort } from "@glimmer/common/testing/filler";
import "@glimmer/elements";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { renderGalleryRow, renderGalleryTable } from "./_helpers";

export default {
    default: {
        render({ host }) {
            const computedStyle = getComputedStyle(host);

            const lineHeightP = html`<p>${fillerHtmlStort}</p>`;

            const tables = [
                renderGalleryTable("Family", [
                    renderGalleryRow(computedStyle, "--font-sans", "font-family", "Example text"),
                    renderGalleryRow(computedStyle, "--font-serif", "font-family", "Example text"),
                    renderGalleryRow(computedStyle, "--font-mono", "font-family", "Example text"),
                ]),
                renderGalleryTable("Size", [
                    renderGalleryRow(computedStyle, "--font-size-2xs", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-xs", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-s", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-m", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-l", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-2xl", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-3xl", "font-size", "Example text"),
                    renderGalleryRow(computedStyle, "--font-size-4xl", "font-size", "Example text"),
                ]),
                renderGalleryTable("Weight", [
                    renderGalleryRow(computedStyle, "--font-weight-light", "font-weight", "Example text"),
                    renderGalleryRow(computedStyle, "--font-weight-normal", "font-weight", "Example text"),
                    renderGalleryRow(computedStyle, "--font-weight-semibold", "font-weight", "Example text"),
                    renderGalleryRow(computedStyle, "--font-weight-bold", "font-weight", "Example text"),
                ]),
                renderGalleryTable("Line height", [
                    renderGalleryRow(computedStyle, "--line-height-xs", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--line-height-s", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--line-height-m", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--line-height-l", "line-height", lineHeightP),
                    renderGalleryRow(computedStyle, "--line-height-xl", "line-height", lineHeightP),
                ]),
                renderGalleryTable("Letter spacing", [
                    renderGalleryRow(computedStyle, "--letter-spacing-xs", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--letter-spacing-s", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--letter-spacing-m", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--letter-spacing-l", "letter-spacing", "Example text"),
                    renderGalleryRow(computedStyle, "--letter-spacing-xl", "letter-spacing", "Example text"),
                ]),
            ];

            return html`${tables}`;
        },
    },
} satisfies GalleryEntries;
