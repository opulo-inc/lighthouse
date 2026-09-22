/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export function downloadText(text: string, filename: string, type: string) {
    return downloadBlob(new Blob([text], { type }), filename);
}

export function downloadBlob(blob: Blob, filename: string) {
    return downloadURL(URL.createObjectURL(blob), filename);
}

export function downloadURL(url: string, filename: string) {
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.target = "_blank";
    anchor.click();
}
