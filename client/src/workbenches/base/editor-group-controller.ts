/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { isString } from "@glimmer/common/types";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements";
import { html, type ReactiveController, type ReactiveControllerHost } from "@glimmer/lit";
import { type EditorState, EditorStore } from "./editor";
import { type EditorGroupState, EditorGroupStore } from "./editor-group";
import type { EditorCloseEvent, EditorSubmitEvent } from "./events";
import { confirmUnsavedChanges } from "./helpers";

export interface IEditorGroupCallbacks<T extends object> {
    editorOpenedCallback?(editor: EditorState<T>): any;
    editorClosedCallback?(editor: EditorState<T>): any;
    editorSubmittedCallback?(editor: EditorState<T>): any;
}

type EditorGroupControllerConfig<T extends object> = {
    id(item: T): string;
    tabName(item: T): string;
};

export class EditorGroupController<T extends object> implements ReactiveController {
    constructor(
        public readonly host: ReactiveControllerHost & IEditorGroupCallbacks<T> & HTMLElement,
        public readonly adapter: EditorGroupControllerConfig<T>,
    ) {
        host.addController(this);
    }

    private _subscription?: IDisposable;

    hostConnected(): void {
        this._subscription = this.store.onStateChange(() => {
            this.host.requestUpdate();
        });
        this.host.addEventListener("--workbench-editor-close", this._handleEditorClose);
        this.host.addEventListener(
            "--workbench-editor-submit",
            this._handleEditorSubmit as (e: EditorSubmitEvent<object>) => void,
        );
    }

    hostDisconnected(): void {
        this._subscription?.dispose();
        this.host.removeEventListener("--workbench-editor-close", this._handleEditorClose);
        this.host.removeEventListener(
            "--workbench-editor-submit",
            this._handleEditorSubmit as (e: EditorSubmitEvent<object>) => void,
        );
    }

    /* State */

    public readonly store = new EditorGroupStore<T>();

    public get state(): Readonly<EditorGroupState<T>> {
        return this.store.state;
    }

    get current(): EditorStore<T> | null {
        return this.store.getCurrentEditor() ?? null;
    }

    /* Actions */

    open(item: T, initial?: Partial<EditorState<T>>) {
        const id = this.adapter.id(item);
        const editor = this.store.addEditor(id, item, initial);
        this.host.editorOpenedCallback?.(editor.state);
    }

    async close(itemOrId: T | string, force: boolean = false) {
        const id = isString(itemOrId) ? itemOrId : this.adapter.id(itemOrId);

        const editor = this.store.getEditor(id);
        if (!editor) {
            return;
        }

        if (!force && editor.state.modified) {
            if (!(await confirmUnsavedChanges())) {
                return false;
            }
        }

        this.store.removeEditor(editor);
        this.host.editorClosedCallback?.(editor.state);

        return true;
    }

    deselect() {
        this.store.setCurrentEditor(null);
    }

    /* Rendering */

    renderTabs() {
        const { current, editors } = this.state;

        const tabs = [];

        for (const editor of editors.values()) {
            const id = this.adapter.id(editor.state.item);
            const name = this.adapter.tabName(editor.state.item);
            tabs.push(
                html`<gl-dynamic-tab
                    value=${id}
                    icon="memory"
                    ?selected=${id === current}
                    ?modified=${editor.state.modified}
                    >${name || "Untitled"}</gl-dynamic-tab
                >`,
            );
        }

        return html`<gl-dynamic-tabs
            slot="tabs"
            @--tab-change=${this._handleTabChange}
            @--tab-close=${this._handleTabClose}>
            ${tabs}
        </gl-dynamic-tabs>`;
    }

    /* Event handlers */

    private _handleTabClose = ({ tab, next }: TabCloseEvent) => {
        // Capture early, since the async call below can happen after the tab is modified by lit updating the
        // element.
        const { selected, value } = tab;

        void this.close(value).then((didClose) => {
            if (didClose && selected) {
                this.store.setCurrentEditor(next?.value ?? null);
            }
        });
    };

    private _handleTabChange = ({ tab }: TabChangeEvent) => {
        this.store.setCurrentEditor(tab?.value ?? null);
    };

    private _handleEditorClose = (e: EditorCloseEvent) => {
        if (this.state.current) {
            void this.close(this.state.current);
        }
    };

    private _handleEditorSubmit = (e: EditorSubmitEvent<T>) => {
        this.host.editorSubmittedCallback?.(e.editor);
    };
}
