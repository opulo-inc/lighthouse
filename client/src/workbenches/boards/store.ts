/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { create } from "@glimmer/common/yrsa";
import {
    makeBoardDefn,
    makeBoardFiducialDefn,
    makeBoardPartDefn,
    projectStore,
    type BoardDefn,
    type BoardFiducialDefn,
    type BoardPartDefn,
    type FiducialDefn,
    type PartDefn,
} from "@glimmer/stores/project";
import { confirmUnsavedChanges } from "../base";
import { createEditorGroupStore, createEditorStore } from "../base/editors2";
import { editorStoreCreator, makeEditorForItem, type EditorStoreState } from "../base/editors2/editor-store";

/* Factories for creating editors for new items */

export const makeBoardDefnEditor = makeEditorForItem((item) => item.ulid, makeBoardDefn);
export const makeBoardPartDefnEditor = makeEditorForItem((item) => item.ulid, makeBoardPartDefn);
export const makeBoardFiducialDefnEditor = makeEditorForItem((item) => item.ulid, makeBoardFiducialDefn);

/* Sub editors for parts and fiducials */

export const partEditorStore = createEditorStore<BoardPartDefn>();
export const fiducialEditorStore = createEditorStore<BoardFiducialDefn>();

export function getActiveSubEditor() {
    return [partEditorStore, fiducialEditorStore].find(({ get }) => get().isOpen()) ?? null;
}
export function isSubEditorModified() {
    return getActiveSubEditor()?.get().modified ?? false;
}
export function closeSubEditor() {
    getActiveSubEditor()?.get().close();
}
export function openSubEditor(kind: "part" | "fiducial", partOrFiducial: BoardPartDefn | BoardFiducialDefn | null) {
    switch (kind) {
        case "part":
            partEditorStore.set(makeBoardPartDefnEditor(partOrFiducial as BoardPartDefn | null));
            break;
        case "fiducial":
            fiducialEditorStore.set(makeBoardFiducialDefnEditor(partOrFiducial as BoardFiducialDefn | null));
            break;
    }
}
export async function openSubEditorWithPrompt(
    kind: "part" | "fiducial",
    partOrFiducial: BoardPartDefn | BoardFiducialDefn | null,
) {
    if (isSubEditorModified() && !(await confirmUnsavedChanges())) {
        return;
    }
    openSubEditor(kind, partOrFiducial);
}

/* Board editor */

interface BoardEditorStoreState extends EditorStoreState<BoardDefn> {
    savePart: (part: BoardPartDefn) => void;
    removePart: (part: BoardPartDefn) => void;
    saveFiducial: (fiducial: BoardFiducialDefn) => void;
    removeFiducial: (fiducial: BoardFiducialDefn) => void;
}

export const editorStore = create<BoardEditorStoreState>((store) => {
    const editorState = editorStoreCreator<BoardDefn>(store);

    // TODO: Possibly roll this into the base EditorStore?
    const updateItemWithProducer = (producer: (item: BoardDefn) => Partial<BoardDefn>) => {
        const { item, valid, updateItem } = store.get();
        if (!item) {
            return;
        }
        updateItem(producer(item), valid);
    };

    return {
        ...editorState,
        savePart: (part) =>
            updateItemWithProducer(({ part_defns }) => {
                return { part_defns: { ...part_defns, [part.ulid]: part } };
            }),
        removePart: (part) =>
            updateItemWithProducer((board) => {
                const part_defns = { ...board.part_defns };
                delete part_defns[part.ulid];
                return { part_defns };
            }),
        saveFiducial: (fidcuial) =>
            updateItemWithProducer(({ fiducial_defns }) => {
                return { fiducial_defns: { ...fiducial_defns, [fidcuial.ulid]: fidcuial } };
            }),
        removeFiducial: (fiducial) =>
            updateItemWithProducer((board) => {
                const fiducial_defns = { ...board.fiducial_defns };
                delete fiducial_defns[fiducial.ulid];
                return { fiducial_defns };
            }),
    };
});

/* Editor group */

export const editorGroupStore = createEditorGroupStore<BoardDefn>(makeBoardDefnEditor, editorStore);

/* Workbench store */

export type WorkbenchState = {
    boardDefns: Record<string, BoardDefn>;
    partDefns: Record<string, PartDefn>;
    fiducialDefns: Record<string, FiducialDefn>;
};

export type WorkbenchActions = {
    deleteBoard: (board: BoardDefn) => Promise<void>;
    saveBoard: (board: BoardDefn) => Promise<boolean>;
};

export const workbenchStore = create<WorkbenchState & WorkbenchActions>(({ set }) => {
    // TODO: temporary stuff until we get projectStore migrated to Yrsa, once done, we can just
    // use the project store directly in the workbench.
    projectStore.onStateChange(({ changedKeys }) => {
        if (changedKeys?.has("board_defns")) {
            set({ boardDefns: { ...projectStore.state.board_defns } });
        }
        if (changedKeys?.has("part_defns")) {
            set({ partDefns: { ...projectStore.state.part_defns } });
        }
        if (changedKeys?.has("fiducial_defns")) {
            set({ fiducialDefns: { ...projectStore.state.fiducial_defns } });
        }
    });

    return {
        boardDefns: {},
        partDefns: {},
        fiducialDefns: {},
        deleteBoard: async (board) => {
            await projectStore.removeItem(board.ulid);
        },
        saveBoard: async (board) => {
            await wait(1000); // TODO: Remove, this is just for testing
            await projectStore.updateItem(board);
            return true;
        },
    };
});
