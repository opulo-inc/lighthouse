/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type EditorState<T extends object> = {
    id: string;
    item: T;
    valid?: boolean;
    modified?: boolean;
    pending?: boolean;
};
