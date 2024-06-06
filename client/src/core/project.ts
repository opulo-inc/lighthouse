/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/base/store";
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

export interface PartDefn {
    ulid: string;
    name: string;
    description: string;
    package: string;
    part_no: string;
    dimensions: Dimension3d;
    fields: Record<string, string>;
    bottom_vision_script: string;
}

export interface FiducialDefn {
    ulid: string;
}

export interface ScriptDefn {
    ulid: string;
    name: string;
    code: string;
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

export interface BoardFiducialDefn {
    ulid: string;
    fiducial: string;
    location: SidedLocation2d;
    reference: string;
    value: string;
    package: string;
    fields: Record<string, string>;
}

export interface BoardDefn {
    ulid: string;
    name: string;
    description: string;
    part_defns: Record<string, BoardPartDefn>;
    fiducial_defns: Record<string, BoardFiducialDefn>;
}

export interface BoardPart {
    defn: string;
    enabled: boolean;
}

export interface BoardFiducial {
    defn: string;
    enabled: boolean;
}

export interface Board {
    ulid: string;
    defn: string;
    location: SidedLocation2d;
    enabled: boolean;
    parts: BoardPart[];
    fiducials: BoardFiducial[];
}

export type ProjectItem = BoardDefn | PartDefn | FiducialDefn | ScriptDefn | Board;

export class ProjectStore extends Store<ProjectState> {
    constructor() {
        super();
    }

    private get connection() {
        return getConnection();
    }

    public async initialize() {
        // Request initial state
        await this.status();
    }

    public async status(): Promise<ProjectState | null> {
        this.state = await this.connection.call("project.status");
        return this.state;
    }

    public resolve<T extends ProjectItem>(ref: string): T | null {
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
}

export const projectStore = new ProjectStore();
