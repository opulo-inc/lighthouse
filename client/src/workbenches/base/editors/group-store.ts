/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IStore, type StateCreator, create, shallowEqual } from "@glimmer/common/yrsa";
import { type EditorState, type EditorStore } from "./editor-store";

export type EditorGroupState<T> = {
    editors: Record<string, EditorState<T>>;
    currentEditor: string | null;
};

export type EditorGroupActions<T> = {
    getEditor: (id: string) => EditorState<T> | null;
    addEditor: (editor: EditorState<T>) => void;
    removeEditor: (editor: EditorState<T>) => void;
    updateEditor: (editor: EditorState<T>) => void;
    getCurrentEditor: () => EditorState<T> | null;
    setCurrentEditor: (id: string | null) => void;
    openEditor: (editor: EditorState<T>) => void;
    openItem: (item: T | null) => void;
};

export type EditorGroupStoreState<T> = EditorGroupState<T> & EditorGroupActions<T>;
export type EditorGroupStore<T> = IStore<EditorGroupStoreState<T>>;
export type EditorCreator<T> = (item: T | null) => EditorState<T>;

export const editorGroupStoreCreator =
    <T>(createEditor: EditorCreator<T>): StateCreator<EditorGroupStoreState<T>> =>
    ({ get, set }: EditorGroupStore<T>): EditorGroupStoreState<T> => {
        return {
            editors: {},
            currentEditor: null,
            getEditor: (id) => get().editors[id] ?? null,
            addEditor: (editor) => {
                set(({ editors }) => {
                    if (editors[editor.id]) {
                        return {};
                    }
                    return { editors: { ...editors, [editor.id]: editor } };
                });
            },
            removeEditor: (editor) => {
                set(({ editors, currentEditor }) => {
                    const newEditors = { ...editors };
                    delete newEditors[editor.id];

                    if (currentEditor === editor.id) {
                        currentEditor = null;
                    }

                    return { editors: newEditors, currentEditor };
                });
            },
            updateEditor: (editor) => {
                const editors = get().editors;
                const previous = editors[editor.id];
                if (!previous || shallowEqual(editor, previous)) {
                    return;
                }
                const props = {
                    // Note: this is a shallow copy of item, but for this use case this is generally fine.
                    item: editor.item,
                    modified: editor.modified,
                    valid: editor.valid,
                    pending: editor.pending,
                };
                const next = { ...previous, ...props };
                set({ editors: { ...editors, [editor.id]: next } });
            },
            getCurrentEditor: () => {
                const { editors, currentEditor } = get();
                return currentEditor ? (editors[currentEditor] ?? null) : null;
            },
            setCurrentEditor: (id) => {
                set({ currentEditor: id });
            },
            openEditor: (editor) => {
                const { addEditor, setCurrentEditor } = get();
                addEditor(editor);
                setCurrentEditor(editor.id);
            },
            openItem: (item: T | null) => {
                const { openEditor } = get();
                openEditor(createEditor(item));
            },
        };
    };

export function createEditorGroupStore<T>(
    createEditor: EditorCreator<T>,
    editorStore?: EditorStore<T>,
): IStore<EditorGroupStoreState<T>> {
    const groupStore = create(editorGroupStoreCreator(createEditor));
    if (editorStore) {
        connectEditorGroupToEditor(groupStore, editorStore);
    }
    return groupStore;
}

export function connectEditorGroupToEditor<T>(editorGroupStore: EditorGroupStore<T>, editorStore: EditorStore<T>) {
    /* Listens for changes to the Group's currently active editor and reacts by setting the state for the Editor to
       match. This allows using just EditorStore, as the data is just swapped out as the user switches between tabs. */
    editorGroupStore
        .select((s) => s.currentEditor)
        .subscribe((currentEditorId, previousEditorId) => {
            const { getCurrentEditor } = editorGroupStore.get();
            const currentEditor = getCurrentEditor();
            if (currentEditor && currentEditorId !== previousEditorId) {
                editorStore.set({ ...currentEditor });
            }
        });

    /* Listens for changes to the Editor's state and reacts by updating the associated editor in the Group. This lets
       the group appropriately update UI indicators for modified, pending, and so on. This also handles removing the
       editor from the group once it's closed. */
    editorStore
        .select((s) => s)
        .subscribe((s) => {
            const { updateEditor, removeEditor } = editorGroupStore.get();
            if (s.isOpen()) {
                updateEditor(s);
            } else {
                removeEditor(s);
            }
        });
}
