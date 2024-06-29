/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import { makeBoardDefn, ProjectStore, projectStore, type BoardDefn, type BoardPartDefn } from "@glimmer/stores/project";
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
}

export const boardsWorbenchStore = new BoardsWorkbenchStore(projectStore);
