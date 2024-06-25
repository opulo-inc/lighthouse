/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";

export type EditorState<T extends object> = {
    id: string;
    item: T;
    valid: boolean;
    modified: boolean;
};

export class EditorStore<T extends object> extends Store<EditorState<T>> {}
