/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { asClientUrl, asHostUrl } from "@glimmer/rpc";

export function resolveImageUrl(imageUrl: URL | string): URL;
export function resolveImageUrl(imageUrl: URL | string | null | undefined): URL | null;
export function resolveImageUrl(imageUrl: URL | string | null | undefined): URL | null {
    if (!imageUrl) {
        return null;
    }

    const resolved = asHostUrl(imageUrl);

    /* Special case: if this a relative URL to /static, then this should resolve to the client's resources */
    if (resolved.pathname.startsWith("/static/")) {
        return asClientUrl(imageUrl);
    }

    /* Special case: if this is a stub-generated image, which is usually seen in gallery entries, then resolve to our
    placeholder image */
    if (resolved.pathname.startsWith("/managed-images/00000")) {
        return new URL("/static/images/color-bars-eye.svg", window.location.href);
    }

    return resolved;
}
