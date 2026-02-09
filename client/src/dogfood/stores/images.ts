/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { resolveHostUrl } from "@glimmer/stores/connection";

export function resolveImageUrl(imageUrl: URL | string): URL;
export function resolveImageUrl(imageUrl: URL | string | null | undefined): URL | null;
export function resolveImageUrl(imageUrl: URL | string | null | undefined): URL | null {
    if (!imageUrl) {
        return null;
    }

    const parsed = new URL(imageUrl, window.location.href);

    if (parsed.pathname.startsWith("/static/")) {
        return parsed;
    }

    /* Special case: this is a stub-generated image, which is usually seen in gallery entries */
    if (parsed.pathname.startsWith("/managed-images/00000")) {
        return new URL("/static/images/color-bars-eye.svg", window.location.href);
    }

    console.log(imageUrl, parsed);

    return resolveHostUrl(parsed);
}
