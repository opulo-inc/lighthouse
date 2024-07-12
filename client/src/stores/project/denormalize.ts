/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ProjectState } from "./store";
import type { Board } from "./types";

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
