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

/**
 * A small helper for creating an editor for a given item.
 *
 * If given an existing item, it'll deeply clone the item and create an editor
 * that's marked as unmodified. If given null, it'll call `makeItem()` to create
 * a new item and the editor will be marked as modified.
 */
export function makeEditorCreator<T>(getId: (item: T) => string, makeItem: () => T) {
    return (item?: T | null | undefined) => {
        const itemOrNewItem = item ?? makeItem();
        return {
            id: getId(itemOrNewItem),
            item: window.structuredClone(itemOrNewItem),
            valid: true,
            modified: !(itemOrNewItem === item),
            pending: false,
        };
    };
}
