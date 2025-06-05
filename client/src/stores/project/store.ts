/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isString } from "@glimmer/common/types";
import { create } from "@glimmer/common/yrsa";
import { connectionCall, onConnect, subscribeOnConnect } from "@glimmer/stores/connection";
import { findCollectionForItem, findCollectionForKey, findItemByKey } from "./collection-helper";
import {
    Predicates,
    type Board,
    type BoardDefn,
    type FiducialDefn,
    type PartDefn,
    type ProjectItem,
    type ScriptDefn,
} from "./types";

/* Store */

export type ProjectState = {
    version: string;
    name: string;
    part_defns: Record<string, PartDefn>;
    fiducial_defns: Record<string, FiducialDefn>;
    script_defns: Record<string, ScriptDefn>;
    board_defns: Record<string, BoardDefn>;
    boards: Record<string, Board>;
};

export type ProjectActions = {
    initialize: () => void;
    getState: () => Promise<ProjectState>;
    resolveItem: <T extends ProjectItem>(ulid: string) => T | null;
    updateItem: (item: ProjectItem) => Promise<void>;
    removeItem: (itemOrUlid: ProjectItem | string) => Promise<void>;
};

export type ProjectStore = ProjectState & ProjectActions;

export const projectStore = create<ProjectStore>(({ get, set }) => {
    return {
        version: "",
        name: "",
        part_defns: {},
        fiducial_defns: {},
        script_defns: {},
        board_defns: {},
        boards: {},

        // Actions
        initialize: () => {
            onConnect(() => void get().getState());
            subscribeOnConnect<[ProjectItem]>("project.on_item_updated", ([item]) => {
                const state = get();
                const collections = projectCollections(state);
                const { name, collection } = findCollectionForItem(collections, item);
                if (collection == null) {
                    console.error("Couldn't find collection for item", item);
                    return;
                }

                // TODO: this is a bit of gross syntax to make sure we update the state immutably. It's equivalent to doing
                // collection[ulid] = item. We have to do this so that the collection on ProjectState changes identity so it'll
                // be noticed by shallowEqual. We may consider replacing this with something like Immer in the future.
                set({ [name]: { ...collection, [item.ulid]: item } });
            });
            subscribeOnConnect<[string]>("project.on_item_removed", ([ulid]) => {
                const state = get();
                const collections = projectCollections(state);
                const { name, collection } = findCollectionForKey(collections, ulid);
                if (collection == null) {
                    console.error("Couldn't find collection for key", ulid);
                    return;
                }

                // TODO: Same as above, this is the immutable equivalent of doing delete collection[ulid].
                const { [ulid]: _, ...rest } = collection;

                set({ [name]: rest });
            });
        },
        getState: async (): Promise<ProjectState> => {
            set(await connectionCall("project.get_state"));
            return get();
        },
        resolveItem: <T extends ProjectItem>(ulid: string): T | null => {
            const state = get();
            const collections = projectCollections(state);
            const item = findItemByKey<ProjectItem>(collections, ulid);
            return item as T;
        },
        updateItem: async (item): Promise<void> => {
            await connectionCall("project.update_item", { item });
        },
        removeItem: async (itemOrUlid) => {
            if (!isString(itemOrUlid)) {
                itemOrUlid = itemOrUlid.ulid;
            }
            return await connectionCall("project.remove_item", { ulid: itemOrUlid });
        },
    };
});

/* Selectors */

export const selectDefnCollections = projectStore.select(
    ({ part_defns, fiducial_defns, board_defns, script_defns }) => ({
        part_defns,
        fiducial_defns,
        board_defns,
        script_defns,
    }),
);

/* Helpers */

function projectCollections(state: ProjectState) {
    return {
        part_defns: { collection: state.part_defns, predicate: Predicates.isPartDefn },
        fiducial_defns: { collection: state.fiducial_defns, predicate: Predicates.isFiducialDefn },
        board_defns: { collection: state.board_defns, predicate: Predicates.isBoardDefn },
        script_defns: { collection: state.script_defns, predicate: Predicates.isScriptDefn },
        boards: { collection: state.boards, predicate: Predicates.isBoard },
    };
}
