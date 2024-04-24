/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Enables live reload when running under esbuild's `serve()`, such as when using `npm run serve`.
 */
export function enableLiveReload() {
    new EventSource("/esbuild").addEventListener("change", () => location.reload());
}
