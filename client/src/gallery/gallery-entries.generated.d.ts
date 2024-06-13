/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/* Type definitions for the generated gallery items file, which is created by esbuild */

import { type GalleryEntries } from "./types";

declare interface Entry {
    name: string;
    group: string;
    entries: GalleryEntries;
    path: string;
}

declare const defs: Entry[];

export default defs;
