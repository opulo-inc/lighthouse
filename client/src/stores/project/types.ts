/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ulid } from "ulid";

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

export const Predicates = {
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
