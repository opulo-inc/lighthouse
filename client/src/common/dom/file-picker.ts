/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "../async";

/**
 * File picker utility for local files.
 *
 * Essentially an incomplete polyfill for https://developer.mozilla.org/en-US/docs/Web/API/Window/showOpenFilePicker
 */

export type Options = {
    multiple?: boolean;
    accept?: string;
};

export function showOpenFilePicker(options?: Options): Promise<File[]> {
    const p = new DeferredPromise<File[]>();
    const input = document.createElement("input");

    input.type = "file";
    input.style.display = "none";
    input.multiple = options?.multiple ?? false;
    input.accept = options?.accept ?? "";

    input.onchange = (event) => {
        const files = (event.target as HTMLInputElement).files;
        if (files && files.length > 0) {
            p.resolve(Array.from(files));
        } else {
            p.resolve([]);
        }
    };

    input.oncancel = () => {
        p.resolve([]);
    };

    input.click();

    return p;
}
