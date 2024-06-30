/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import {
    makeBoardDefn,
    makeBoardPartDefn,
    ProjectStore,
    projectStore,
    type BoardDefn,
    type BoardPartDefn,
} from "@glimmer/stores/project";
import { EditorGroupPlugin, type EditorState } from "../base";

export interface BoardEditorState extends EditorState<BoardDefn> {
    partEditor?: EditorState<BoardPartDefn> | null;
}

interface BoardsWorkbenchState {
    editors: Map<string, BoardEditorState>;
    currentEditor: string | null;
}

export class BoardsWorkbenchStore extends Store<BoardsWorkbenchState> {
    public editorGroup: EditorGroupPlugin<BoardEditorState>;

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

    getPartDefns() {
        return this.projectStore.state.part_defns;
    }

    /* Board editor */

    getEditorPartDefns() {
        return this.editorGroup.getCurrentEditorItem()?.part_defns ?? null;
    }

    /* Board part editor */

    getBoardPartEditor(): EditorState<BoardPartDefn> | null {
        return this.editorGroup.getCurrentEditor()?.partEditor ?? null;
    }

    updateBoardPartEditor(state: EditorState<BoardPartDefn>) {
        const partEditor = this.getBoardPartEditor();
        this.editorGroup.updateCurrentEditor({ partEditor: { ...partEditor, ...state } });
    }

    openBoardPartEditor(part?: BoardPartDefn) {
        part ??= makeBoardPartDefn();

        // TODO: check if the editor already has an item open

        const partEditor = { id: part.ulid, item: part, modified: false, valid: true, pending: false };

        this.editorGroup.updateCurrentEditor({ partEditor });
    }

    async closeBoardPartEditor(prompter?: () => Promise<boolean>) {
        const partEditor = this.getBoardPartEditor();
        if (!partEditor) {
            return;
        }

        if (partEditor?.modified && prompter) {
            if (!(await prompter())) {
                return false;
            }
        }

        this.editorGroup.updateCurrentEditor({ partEditor: null });

        return true;
    }

    saveBoardPartEditor(part: BoardPartDefn) {
        const board = this.editorGroup.getCurrentEditorItem();
        if (!board) {
            return;
        }
        const part_defns = board.part_defns;

        part_defns[part.ulid] = part;

        this.editorGroup.updateCurrentEditor({ modified: true, item: board });
    }

    removeBoardPart(part: BoardPartDefn) {
        const board = this.editorGroup.getCurrentEditorItem();
        if (!board) {
            return;
        }
        const part_defns = board.part_defns;

        delete part_defns[part.ulid];

        this.editorGroup.updateCurrentEditor({ item: board });
    }
}

export const boardsWorbenchStore = new BoardsWorkbenchStore(projectStore);
