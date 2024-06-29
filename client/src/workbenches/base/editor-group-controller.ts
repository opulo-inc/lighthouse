/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements";
import { html, type ReactiveController, ReactiveElement } from "@glimmer/lit";
import { type EditorState, EditorStore } from "./editor";
import { type EditorGroupState, EditorGroupStore } from "./editor-group";
import type { EditorCloseEvent } from "./events";
import { confirmUnsavedChanges } from "./helpers";

export interface IEditorGroupCallbacks<T extends object> {
    editorOpenedCallback?(editor: EditorState<T>): any;
    editorClosedCallback?(editor: EditorState<T>): any;
    editorSubmittedCallback?(editor: EditorState<T>): boolean | Promise<boolean>;
}

type EditorGroupControllerOptions<T extends object> = {
    tabName(item: T): string;
};

export class EditorGroupController<T extends object> implements ReactiveController {
    constructor(
        public readonly host: ReactiveElement & IEditorGroupCallbacks<T>,
        public readonly store: EditorGroupStore<T>,
        public readonly options: EditorGroupControllerOptions<T>,
    ) {
        host.addController(this);
    }

    private _subscription?: IDisposable;

    hostConnected(): void {
        this._subscription = this.store.onStateChange(() => {
            this.host.requestUpdate();
        });
        // By listening on the renderRoot and calling e.stopPropagation, we can nest editor groups without their events
        // "leaking" up to the parent group.
        this.host.renderRoot.addEventListener("--workbench-editor-close", this._handleEditorClose as EventListener);
    }

    hostDisconnected(): void {
        this._subscription?.dispose();
        this.host.renderRoot.removeEventListener("--workbench-editor-close", this._handleEditorClose as EventListener);
    }

    /* State */

    public get state(): Readonly<EditorGroupState<T>> {
        return this.store.state;
    }

    get current(): EditorStore<T> | null {
        return this.store.getCurrentEditor() ?? null;
    }

    /* Actions */

    open(item: T, initial?: Partial<EditorState<T>>) {
        const editor = this.store.addEditor(item, initial);
        this.host.editorOpenedCallback?.(editor.state);
    }

    openNew() {
        const editor = this.store.addNewEditor();
        this.host.editorOpenedCallback?.(editor.state);
    }

    async close(itemOrId: T | string, force: boolean = false) {
        const editor = this.store.getEditor(itemOrId);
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
            const { item, id, modified } = editor.state;
            const name = this.options.tabName(item);

            tabs.push(
                html`<gl-dynamic-tab
                    value=${editor.state.id}
                    icon="memory"
                    ?selected=${id === current}
                    ?modified=${modified}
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

    private _handleTabClose = (e: TabCloseEvent) => {
        e.stopPropagation();

        // Capture early, since the async call below can happen after the tab is modified by lit updating the
        // element.
        const {
            tab: { selected, value },
            next,
        } = e;

        void this.close(value).then((didClose) => {
            if (didClose && selected) {
                this.store.setCurrentEditor(next?.value ?? null);
            }
        });
    };

    private _handleTabChange = (e: TabChangeEvent) => {
        e.stopPropagation();
        this.store.setCurrentEditor(e.tab?.value ?? null);
    };

    private _handleEditorClose = (e: EditorCloseEvent) => {
        e.stopPropagation();
        if (this.state.current) {
            void this.close(this.state.current, e.force);
        }
    };
}
