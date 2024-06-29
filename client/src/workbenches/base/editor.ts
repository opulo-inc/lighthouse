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

export type EditorStoreActions<T> = {
    saveItem(item: T): void | Promise<void>;
};

export class EditorStore<T extends object> extends Store<EditorState<T>> {
    constructor(
        public readonly actions: EditorStoreActions<T>,
        initialState: Omit<EditorState<T>, "valid" | "modified">,
    ) {
        super({ valid: true, modified: false, ...initialState });
    }

    async saveItem() {
        await this.actions.saveItem(this.state.item);
        this.state = { modified: false };
    }
}
