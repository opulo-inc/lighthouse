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

            const sizeDiv = html`<div
                style="width: var(--size); height: var(--size); background: var(--color-purple-600);"></div>`;

            return html`${renderGalleryTable("Size", [
                renderGalleryRow(computedStyle, "--size-0", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-2", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-4", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-6", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-8", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-12", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-16", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-20", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-24", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-28", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-32", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-36", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-40", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-44", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-48", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-64", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-80", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-96", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-112", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-128", "--size", sizeDiv),
            ])}
            ${renderGalleryTable("Container size", [
                renderGalleryRow(computedStyle, "--size-container-1", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-2", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-3", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-4", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-5", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-6", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-7", "--size", sizeDiv),
                renderGalleryRow(computedStyle, "--size-container-8", "--size", sizeDiv),
            ])}`;
        },
    },
} satisfies GalleryEntries;
