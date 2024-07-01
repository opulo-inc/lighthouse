/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import {
    makeBoardDefn,
    makeBoardFiducialDefn,
    makeBoardPartDefn,
    ProjectStore,
    projectStore,
    type BoardDefn,
    type BoardFiducialDefn,
    type BoardPartDefn,
} from "@glimmer/stores/project";
import { EditorGroupPlugin, EditorPlugin, type EditorState, type Prompter } from "../base";

export interface BoardEditorState extends EditorState<BoardDefn> {
    partEditor?: EditorState<BoardPartDefn> | null;
    fiducialEditor?: EditorState<BoardFiducialDefn> | null;
}

interface BoardsWorkbenchState {
    editors: Map<string, BoardEditorState>;
    currentEditor: string | null;
}

export class BoardsWorkbenchStore extends Store<BoardsWorkbenchState> {
    public editorGroup: EditorGroupPlugin<BoardEditorState>;
    public boardPartEditor: EditorPlugin<EditorState<BoardPartDefn>>;
    public boardFiducialEditor: EditorPlugin<EditorState<BoardFiducialDefn>>;

    constructor(
        public readonly projectStore: ProjectStore,
        initialState?: Partial<BoardsWorkbenchState>,
    ) {
        super({
            editors: new Map(),
            currentEditor: null,
            ...initialState,
        });

        this.editorGroup = new EditorGroupPlugin({
            getState: () => {
                return {
                    editors: this.state.editors,
                    current: this.state.currentEditor,
                };
            },
            setState: (state) => {
                this.state = { editors: state.editors, currentEditor: state.current };
            },
            createEditor(existingItem?: BoardDefn) {
                const item = existingItem ?? makeBoardDefn();
                return { id: item.ulid, item: item };
            },
        });

        this.boardPartEditor = new EditorPlugin({
            getState: () => {
                return this.editorGroup.currentEditor?.partEditor ?? null;
            },
            setState: (state) => {
                this.editorGroup.currentEditor = { partEditor: state };
            },
            clearState: () => {
                this.editorGroup.currentEditor = { partEditor: null };
            },
            createEditor: (item: BoardPartDefn | null) => {
                const itemOrNew = item ?? makeBoardPartDefn();
                const isNew = itemOrNew === item;
                return {
                    id: itemOrNew.ulid,
                    item: itemOrNew,
                    modified: isNew,
                };
            },
        });

        this.boardFiducialEditor = new EditorPlugin({
            getState: () => {
                return this.editorGroup.currentEditor?.fiducialEditor ?? null;
            },
            setState: (state) => {
                if (state === null) {
                    this.editorGroup.currentEditor = { fiducialEditor: null };
                    return;
                }
                this.editorGroup.currentEditor = { fiducialEditor: state };
            },
            clearState: () => {
                this.editorGroup.currentEditor = { fiducialEditor: null };
            },
            createEditor: (item: BoardFiducialDefn | null) => {
                const itemOrNew = item ?? makeBoardFiducialDefn();
                const isNew = itemOrNew === item;
                return {
                    id: itemOrNew.ulid,
                    item: itemOrNew,
                    modified: isNew,
                };
            },
        });

        this.attachStore(projectStore, { watchKeys: ["part_defns", "script_defns", "board_defns"] });
    }

    getBoards() {
        return this.projectStore.state.board_defns;
    }

    getBoard(ulid: string) {
        return this.getBoards()[ulid] ?? null;
    }

    async removeBoard(board: BoardDefn) {
        await this.projectStore.removeItem(board.ulid);
    }

    async saveBoard(board: BoardDefn) {
        await wait(1000); // TODO: Remove, this is just for testing
        await this.projectStore.updateItem(board);
    }

    /* Board editor */

    getProjectPartDefns() {
        return this.projectStore.state.part_defns;
    }

    getProjectFiducialDefns() {
        return this.projectStore.state.fiducial_defns;
    }

    get currentBoard(): BoardDefn | null {
        return this.editorGroup.currentEditor?.item ?? null;
    }
    set currentBoard(value: BoardDefn) {
        this.editorGroup.currentEditor = { item: value, modified: true };
    }

    getBoardPartDefns() {
        return this.currentBoard?.part_defns ?? null;
    }

    removeBoardPart(part: BoardPartDefn) {
        const board = this.currentBoard;
        if (!board) {
            return;
        }
        delete board.part_defns[part.ulid];
        this.currentBoard = board;
    }

    saveBoardPart(part: BoardPartDefn) {
        const board = this.currentBoard;
        if (!board) {
            return;
        }
        board.part_defns[part.ulid] = part;
        this.currentBoard = board;
    }

    getBoardFiducialDefns() {
        return this.currentBoard?.fiducial_defns ?? null;
    }

    removeBoardFiducial(fiducial: BoardFiducialDefn) {
        const board = this.currentBoard;
        if (!board) {
            return;
        }
        delete board.fiducial_defns[fiducial.ulid];
        this.currentBoard = board;
    }

    saveBoardFiducial(fiducial: BoardFiducialDefn) {
        const board = this.currentBoard;
        if (!board) {
            return;
        }
        board.fiducial_defns[fiducial.ulid] = fiducial;
        this.currentBoard = board;
    }

    async openBoardSideEditor(
        kind: "part" | "fiducial",
        partOrFiducial: BoardPartDefn | BoardFiducialDefn | null,
        prompter: Prompter,
    ) {
        // Is any part / fiducial currently open?
        const currentEditor = [this.boardPartEditor, this.boardFiducialEditor].find((x) => x.isOpen);

        if (currentEditor && currentEditor.isModified) {
            if (!(await prompter())) {
                return;
            }
        }

        currentEditor?.close();

        switch (kind) {
            case "part":
                return this.boardPartEditor.open(partOrFiducial as BoardPartDefn | null);
            case "fiducial":
                return this.boardFiducialEditor.open(partOrFiducial as BoardFiducialDefn | null);
        }
    }
}

export const boardsWorbenchStore = new BoardsWorkbenchStore(projectStore);
