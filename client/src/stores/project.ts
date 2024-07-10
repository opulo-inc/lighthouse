/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isString } from "@glimmer/common/types";
import { create } from "@glimmer/common/yrsa";
import { ulid } from "ulid";
import { connectionCall, onConnect, subscribeOnConnect } from "./connection";

export interface Dimension3d {
    x: string;
    y: string;
    z: string;
}

export interface SidedLocation2d {
    x: string;
    y: string;
    rotation: string;
    side: "front" | "back";
}

export function makeSidedLocation2d(initial?: Partial<SidedLocation2d>): SidedLocation2d {
    return {
        x: "0",
        y: "0",
        rotation: "0",
        side: "front",
    };
}

interface _ProjectItemBase {
    kind: string;
}

export interface PartDefn extends _ProjectItemBase {
    ulid: string;
    name: string;
    description: string;
    package: string;
    part_no: string;
    dimensions: Dimension3d;
    fields: Record<string, string>;
    bottom_vision_script: string | null;
}

export function makePartDefn(initial?: Partial<PartDefn>): PartDefn {
    return {
        kind: "PartDefn",
        ulid: ulid(),
        name: "Untitled",
        description: "",
        package: "",
        part_no: "",
        dimensions: { x: "0", y: "0", z: "0" },
        fields: {},
        bottom_vision_script: null,
        ...initial,
    };
}

export interface FiducialDefn extends _ProjectItemBase {
    ulid: string;
    name: string;
    description: string;
    top_vision_script: string | null;
}

export function makeFiducialDefn(initial?: Partial<FiducialDefn>): FiducialDefn {
    return {
        kind: "FiducialDefn",
        ulid: ulid(),
        name: "Untitled",
        description: "",
        top_vision_script: null,
        ...initial,
    };
}

export interface ScriptDefn extends _ProjectItemBase {
    ulid: string;
    name: string;
    code: string;
}

export function makeScriptDefn(initial?: Partial<ScriptDefn>): ScriptDefn {
    return {
        kind: "ScriptDefn",
        ulid: ulid(),
        name: "Untitled",
        code: "",
    };
}

export interface BoardPartDefn {
    ulid: string;
    part: string;
    location: SidedLocation2d;
    reference: string;
    value: string;
    package: string;
    do_not_place: boolean;
    fields: Record<string, string>;
}

export function makeBoardPartDefn(initial?: Partial<BoardPartDefn>): BoardPartDefn {
    return {
        ulid: ulid(),
        part: "",
        location: makeSidedLocation2d(),
        reference: "?",
        value: "",
        package: "",
        do_not_place: false,
        fields: {},
        ...initial,
    };
}

export interface BoardFiducialDefn {
    ulid: string;
    fiducial: string;
    location: SidedLocation2d;
    reference: string;
    value: string;
    package: string;
    fields: Record<string, string>;
}

export function makeBoardFiducialDefn(initial?: Partial<BoardFiducialDefn>): BoardFiducialDefn {
    return {
        ulid: ulid(),
        fiducial: "",
        location: makeSidedLocation2d(),
        reference: "?",
        value: "",
        package: "",
        fields: {},
        ...initial,
    };
}

export interface BoardDefn extends _ProjectItemBase {
    ulid: string;
    name: string;
    description: string;
    part_defns: Record<string, BoardPartDefn>;
    fiducial_defns: Record<string, BoardFiducialDefn>;
}
export type BoardDefnItem = BoardPartDefn | BoardFiducialDefn;

export function makeBoardDefn(initial?: Partial<BoardDefn>): BoardDefn {
    return {
        kind: "BoardDefn",
        ulid: ulid(),
        name: "Untitled",
        description: "",
        part_defns: {},
        fiducial_defns: {},
        ...initial,
    };
}

export interface BoardPart extends _ProjectItemBase {
    defn: string;
    enabled: boolean;
}

export interface BoardFiducial extends _ProjectItemBase {
    defn: string;
    enabled: boolean;
}

export interface Board extends _ProjectItemBase {
    ulid: string;
    defn: string;
    location: SidedLocation2d;
    enabled: boolean;
    parts: BoardPart[];
    fiducials: BoardFiducial[];
}

export type ProjectItem = BoardDefn | PartDefn | FiducialDefn | ScriptDefn | Board;

function isObjectWithKind(item: unknown, kind: string) {
    return (item as Record<string, string>)?.["kind"] === kind;
}

const predicates = {
    isBoardDefn(item: unknown): item is BoardDefn {
        return isObjectWithKind(item, "BoardDefn");
    },
    isPartDefn(item: unknown): item is PartDefn {
        return isObjectWithKind(item, "PartDefn");
    },
    isFiducialDefn(item: unknown): item is FiducialDefn {
        return isObjectWithKind(item, "FiducialDefn");
    },
    isScriptDefn(item: unknown): item is ScriptDefn {
        return isObjectWithKind(item, "ScriptDefn");
    },
    isBoard(item: unknown): item is Board {
        return isObjectWithKind(item, "Board");
    },
};

function projectCollections(state: ProjectState) {
    return {
        part_defns: { collection: state.part_defns, predicate: predicates.isPartDefn },
        fiducial_defns: { collection: state.fiducial_defns, predicate: predicates.isFiducialDefn },
        board_defns: { collection: state.board_defns, predicate: predicates.isBoardDefn },
        script_defns: { collection: state.script_defns, predicate: predicates.isScriptDefn },
        boards: { collection: state.boards, predicate: predicates.isBoard },
    };
}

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
    getStatus: () => Promise<ProjectState>;
    resolveItem: <T extends ProjectItem>(ulid: string) => T | null;
    saveItem: (item: ProjectItem) => Promise<void>;
    deleteItem: (itemOrUlid: ProjectItem | string) => Promise<void>;
};

export type ProjectStoreState = ProjectState & ProjectActions;

export const projectStore = create<ProjectStoreState>(({ get, set }) => {
    onConnect(() => void get().getStatus());
    subscribeOnConnect<[ProjectItem]>("event.project.item_updated", ([item]) => {
        const state = get();
        const collections = projectCollections(state);
        const { name, collection } = CollectionHelper.findCollectionForItem(collections, item);
        if (collection == null) {
            console.error("Couldn't find collection for item", item);
            return;
        }

        // TODO: this is a bit of gross syntax to make sure we update the state immutably. It's equivalent to doing
        // collection[ulid] = item. We have to do this so that the collection on ProjectState changes identity so it'll
        // be noticed by shallowEqual. We may consider replacing this with something like Immer in the future.
        set({ [name]: { ...collection, [item.ulid]: item } });
    });
    subscribeOnConnect<[string]>("event.project.item_removed", ([ulid]) => {
        const state = get();
        const collections = projectCollections(state);
        const { name, collection } = CollectionHelper.findCollectionForKey(collections, ulid);
        if (collection == null) {
            console.error("Couldn't find collection for key", ulid);
            return;
        }

        // TODO: Same as above, this is the immutable equivalent of doing delete collection[ulid].
        const { [ulid]: _, ...rest } = collection;

        set({ [name]: rest });
    });

    return {
        version: "",
        name: "",
        part_defns: {},
        fiducial_defns: {},
        script_defns: {},
        board_defns: {},
        boards: {},

        // Actions

        getStatus: async () => {
            set(await connectionCall("project.status"));
            return get();
        },
        resolveItem: <T extends ProjectItem>(ulid: string): T | null => {
            const state = get();
            const collections = projectCollections(state);
            const item = CollectionHelper.findItemByKey<ProjectItem>(collections, ulid);
            return item as T;
        },
        saveItem: async (item) => await connectionCall("project.update_item", { item }),
        deleteItem: async (itemOrUlid) => {
            if (!isString(itemOrUlid)) {
                itemOrUlid = itemOrUlid.ulid;
            }
            return await connectionCall("project.remove_item", { ulid: itemOrUlid });
        },
    };
});

/* Exported helpers */

export const selectDefnCollections = projectStore.select(
    ({ part_defns, fiducial_defns, board_defns, script_defns }) => ({
        part_defns,
        fiducial_defns,
        board_defns,
        script_defns,
    }),
);

/* Helpers for dealing with collections */

type Collection<T = unknown> = { collection: Record<string, T>; predicate: (T: unknown) => boolean };
type NamedCollections<T = unknown> = Record<string, Collection<T>>;

const CollectionHelper = {
    findCollectionForKey(collections: NamedCollections, key: string) {
        for (const [name, { collection }] of Object.entries(collections)) {
            if (collection[key]) {
                return { name, collection };
            }
        }
        return { name: "", collection: null };
    },
    findCollectionForItem<T>(collections: NamedCollections<T>, item: T) {
        for (const [name, { collection, predicate }] of Object.entries(collections)) {
            if (predicate?.(item)) {
                return { name, collection };
            }
        }
        return { name: "", collection: null };
    },
    findItemByKey<T>(collections: NamedCollections<T>, key: string): T | null {
        const { collection } = this.findCollectionForKey(collections, key);
        return collection ? (collection[key] as T) ?? null : null;
    },
};

/* Other helpers */

// TODO: This is only used by the soon to be reworked Project workbench.
export function denormalizeBoard(state: ProjectState, board: Board) {
    const boardDefn = state.board_defns[board.defn];
    if (!boardDefn) {
        return null;
    }

    const parts = [];
    const fiducials = [];

    for (const part of board.parts) {
        const boardPartDefn = boardDefn.part_defns[part.defn];
        if (!boardPartDefn) {
            continue;
        }
        const partDefn = state.part_defns[boardPartDefn.part];
        if (!partDefn) {
            continue;
        }
        const fullPart = {
            ...partDefn,
            ...boardPartDefn,
            ...part,
        };
        parts.push(fullPart);
    }

    for (const fiducial of board.fiducials) {
        const boardFiducialDefn = boardDefn.fiducial_defns[fiducial.defn];
        if (!boardFiducialDefn) {
            continue;
        }
        const fiducialDefn = state.fiducial_defns[boardFiducialDefn.fiducial];
        if (!fiducialDefn) {
            continue;
        }
        const fullFiducial = {
            ...fiducialDefn,
            ...boardFiducialDefn,
            ...fiducial,
        };
        fiducials.push(fullFiducial);
    }

    return {
        ...boardDefn,
        ...board,
        parts,
        fiducials,
    };
}
