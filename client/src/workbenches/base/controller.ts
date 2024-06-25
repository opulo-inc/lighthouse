/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { Store } from "@glimmer/common/store";
import { isString } from "@glimmer/common/types";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements";
import { html, type ReactiveController, type ReactiveControllerHost } from "@glimmer/lit";
import type { WorkbenchEditorCloseEvent } from "./events";
import { confirmUnsavedChanges } from "./helpers";

export type WorkbenchEditorState<T extends object> = {
    id: string;
    item: T;
    valid: boolean;
    modified: boolean;
};

export class WorkbenchEditorStore<T extends object> extends Store<WorkbenchEditorState<T>> {}

export type WorkbenchEditorGroupState<T extends object> = {
    editors: Map<string, WorkbenchEditorStore<T>>;
    current: string | null;
};

export class WorkbenchEditorGroupStore<T extends object> extends Store<WorkbenchEditorGroupState<T>> {
    constructor(initialState?: Partial<WorkbenchEditorGroupState<T>>) {
        super({
            editors: new Map(),
            current: null,
            ...initialState,
        });
    }

    getCurrentEditor(): WorkbenchEditorStore<T> | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
    }

    setCurrentEditor(editorOrId: string | WorkbenchEditorStore<T> | null) {
        const id = isString(editorOrId) ? editorOrId : editorOrId?.state.id ?? null;
        this.state = { current: id };
    }

    getEditor(id: string): WorkbenchEditorStore<T> | null {
        return this.state.editors.get(id) ?? null;
    }

    addEditor(id: string, item: T, initial?: Partial<WorkbenchEditorState<T>>) {
        const { editors } = this.state;

        if (!item) {
            return;
        }

        if (!editors.has(id)) {
            item = window.structuredClone(item);

            const editor = new WorkbenchEditorStore({
                id: id,
                item: item,
                modified: false,
                valid: true,
                ...initial,
            });

            editor.onStateChange(() => this.notifyStateChange(new Set(["editors"])));

            editors.set(id, editor);
        }

        this.state = { editors, current: id };
    }

    removeEditor(editorOrId: string | WorkbenchEditorStore<T>) {
        let { current, editors } = this.state;

        const id = isString(editorOrId) ? editorOrId : editorOrId.state.id;
        const editor = editors.get(id);

        if (editor) {
            editor.dispose();
        }

        editors.delete(id);

        if (current === id) {
            current = null;
        }

        this.state = { editors, current };
    }
}

type EditorGroupControllerConfig<T extends object> = {
    id(item: T): string;
    tabName(item: T): string;
};

export class WorkbenchEditorGroupController<T extends object> implements ReactiveController {
    constructor(
        public readonly host: ReactiveControllerHost & HTMLElement,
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
    }

    hostDisconnected(): void {
        this._subscription?.dispose();
        this.host.removeEventListener("--workbench-editor-close", this._handleEditorClose);
    }

    /* State */

    public readonly store = new WorkbenchEditorGroupStore<T>();

    public get state(): Readonly<WorkbenchEditorGroupState<T>> {
        return this.store.state;
    }

    get current(): WorkbenchEditorStore<T> | null {
        return this.store.getCurrentEditor() ?? null;
    }

    /* Actions */

    open(item: T, initial?: Partial<WorkbenchEditorState<T>>) {
        const id = this.adapter.id(item);
        this.store.addEditor(id, item, initial);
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
                console.log("closed selected tab", tab, next);
                this.store.setCurrentEditor(next?.value ?? null);
            }
        });
    };

    private _handleTabChange = ({ tab }: TabChangeEvent) => {
        this.store.setCurrentEditor(tab?.value ?? null);
    };

    private _handleEditorClose = (e: WorkbenchEditorCloseEvent) => {
        if (this.state.current) {
            void this.close(this.state.current);
        }
    };
}
