/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export function uppercaseFirstLetter(str: string): string {
    return str.charAt(0).toUpperCase() + str.slice(1);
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

export function camelCaseToDash(str: string) {
    return str.replace(/(?=[A-Z])/g, "-$&").toLowerCase();
}
