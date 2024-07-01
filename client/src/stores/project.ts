/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";
import { isString } from "@glimmer/common/types";
import { ulid } from "ulid";
import { getConnection } from "./connection";

export interface ProjectState {
    version: string;
    name: string;
    part_defns: Record<string, PartDefn>;
    fiducial_defns: Record<string, FiducialDefn>;
    script_defns: Record<string, ScriptDefn>;
    board_defns: Record<string, BoardDefn>;
    boards: Record<string, Board>;
}

export function makeProjectState(): ProjectState {
    return {
        version: "",
        name: "",
        part_defns: {},
        fiducial_defns: {},
        script_defns: {},
        board_defns: {},
        boards: {},
    };
}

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

const predicates = {
    isBoardDefn(item: ProjectItem): item is BoardDefn {
        return item.kind === "BoardDefn";
    },
    isPartDefn(item: ProjectItem): item is PartDefn {
        return item.kind === "PartDefn";
    },
    isFiducialDefn(item: ProjectItem): item is FiducialDefn {
        return item.kind === "FiducialDefn";
    },
    isScriptDefn(item: ProjectItem): item is ScriptDefn {
        return item.kind === "ScriptDefn";
    },
    isBoard(item: ProjectItem): item is Board {
        return item.kind === "Board";
    },
};

export class ProjectStore extends Store<ProjectState> {
    constructor() {
        super(makeProjectState());
    }

    private get connection() {
        return getConnection();
    }

    public async initialize() {
        // Subscribe to state changes
        this.connection.subscribe<[ProjectItem]>("event.project.item_updated", ([item]) => {
            const { name, collection } = this._collectionForItem(item);
            if (!collection) {
                return;
            }
            collection[item.ulid] = item;
            this.notifyStateChange(new Set([name]));
        });

        this.connection.subscribe<[string]>("event.project.item_removed", ([ulid]) => {
            for (const { name, collection } of this._allCollections()) {
                if (ulid in collection) {
                    delete collection[ulid];
                    this.notifyStateChange(new Set([name]));
                    break;
                }
            }
            this.notifyStateChange();
        });

        // Request initial state
        await this.status();
    }

    public async status(): Promise<ProjectState | null> {
        this.state = await this.connection.call("project.status");
        return this.state;
    }

    private *_allCollections() {
        yield { name: "part_defns", collection: this.state.part_defns };
        yield { name: "fiducial_defns", collection: this.state.fiducial_defns };
        yield { name: "board_defns", collection: this.state.board_defns };
        yield { name: "script_defns", collection: this.state.script_defns };
        for (const boardDef of Object.values(this.state.board_defns)) {
            yield { name: "board_defns", collection: boardDef.part_defns };
            yield { name: "board_defns", collection: boardDef.fiducial_defns };
        }
    }

    public resolve<T extends ProjectItem>(ref: string | null): T | null {
        if (!ref) {
            return null;
        }

        for (const collection of [
            this.state.part_defns,
            this.state.fiducial_defns,
            this.state.board_defns,
            this.state.script_defns,
        ]) {
            const val = collection[ref];
            if (val !== undefined) {
                return val as T;
            }
        }
        return null;
    }

    public resolveBoardItem<T>(boardDefn: BoardDefn, ref: string): T | null {
        for (const collection of [boardDefn.part_defns, boardDefn.fiducial_defns]) {
            const val = collection[ref];
            if (val !== undefined) {
                return val as T;
            }
        }
        return null;
    }

    public async updateItem(item: ProjectItem) {
        return await this.connection.call("project.update_item", { item });
    }

    public async removeItem(ulid: ProjectItem | string) {
        if (!isString(ulid)) {
            ulid = ulid.ulid;
        }
        return await this.connection.call("project.remove_item", { ulid });
    }

    private _collectionForItem(item: ProjectItem) {
        if (predicates.isBoardDefn(item)) {
            return { name: "board_defns", collection: this.state.board_defns };
        }
        if (predicates.isPartDefn(item)) {
            return { name: "part_defns", collection: this.state.part_defns };
        }
        if (predicates.isFiducialDefn(item)) {
            return { name: "fiducial_defns", collection: this.state.fiducial_defns };
        }
        if (predicates.isScriptDefn(item)) {
            return { name: "script_defns", collection: this.state.script_defns };
        }
        if (predicates.isBoard(item)) {
            return { name: "boards", collection: this.state.boards };
        }
        console.error("Unhandled item", item);
        return { name: "", collection: null };
    }

    public denormalizeBoard(board: Board) {
        const boardDefn = this.state.board_defns[board.defn];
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
            const partDefn = this.state.part_defns[boardPartDefn.part];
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
            const fiducialDefn = this.state.fiducial_defns[boardFiducialDefn.fiducial];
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
}

export const projectStore = new ProjectStore();
