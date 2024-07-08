/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IStore, create } from "@glimmer/common/yrsa";

export type EditorState<T> = {
    id: string;
    item: T | null;
    valid: boolean;
    modified: boolean;
    pending: boolean;
};

export type EditorActions<T> = {
    isOpen: () => boolean;
    close: () => void;
    updateItem: (item: Partial<T>, valid: boolean) => void;
    setPending: (pending: boolean) => void;
};

export type EditorStoreState<T> = EditorState<T> & EditorActions<T>;
export type EditorStore<T> = IStore<EditorStoreState<T>>;

export const editorStoreCreator = <T>({ get, set }: EditorStore<T>): EditorStoreState<T> => {
    return {
        id: "",
        item: null,
        valid: false,
        modified: false,
        pending: false,
        isOpen: () => get().item !== null,
        close: () => set({ item: null, valid: false, modified: false, pending: false }),
        updateItem: (item: Partial<T>, valid: boolean) =>
            set({ item: { ...get().item, ...item } as T, modified: true, valid }),
        setPending: (pending: boolean) => set({ pending }),
    };
};

export function createEditorStore<T>(): IStore<EditorStoreState<T>> {
    return create(editorStoreCreator<T>);
}
