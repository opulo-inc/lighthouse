/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export function randomID(): string {
    /* This is more or less the same as crypto.randomUUID().slice(0, 8), but,
       it works in non-secure contexts. */
    return Array.from(crypto.getRandomValues(new Uint8Array(4)), (b) => `0${(b & 0xff).toString(16)}`.slice(-2)).join(
        "",
    );
}

export function uppercaseFirstLetter(str: string): string {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

export function lowercaseFirstLetter(str: string): string {
    return str.charAt(0).toLowerCase() + str.slice(1);
}

export function stripEnd(str: string, search: string) {
    while (str.endsWith(search)) {
        str = str.slice(0, -search.length);
    }
    return str;
}

export function stripStart(str: string, search: string) {
    while (str.startsWith(search)) {
        str = str.slice(search.length);
    }
    return str;
}

export function dasherize(str: string | symbol): string {
    return String(typeof str === "symbol" ? str.description : str)
        .replace(/([A-Z]($|[a-z]))/g, "-$1")
        .replace(/--/g, "-")
        .replace(/^-|-$/, "")
        .toLowerCase();
}

export function humanize(str: string): string {
    return uppercaseFirstLetter(str.replaceAll(/[-_]/g, " "));
}
