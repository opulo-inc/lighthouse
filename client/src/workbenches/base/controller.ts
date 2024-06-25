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

export type WorkbenchEditorState<T = unknown> = {
    item: T;
    valid: boolean;
    modified: boolean;
};

export class WorkbenchEditorStore<T> extends Store<WorkbenchEditorState<T>> {}

export type WorkbenchEditorSetState<T> = {
    editors: Map<string, WorkbenchEditorStore<T>>;
    current: string | null;
};

export class WorkbenchEditorSetStore<T> extends Store<WorkbenchEditorSetState<T>> {
    private _subscriptions = new WeakMap<object, IDisposable>();

    constructor(initialState?: Partial<WorkbenchEditorSetState<T>>) {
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

    clearCurrentEditor() {
        this.state = { current: null };
    }

    addEditor(id: string, item: T | null, initial?: Partial<WorkbenchEditorState<T>>) {
        const { editors } = this.state;

        if (!item) {
            return;
        }

        if (!editors.has(id)) {
            item = window.structuredClone(item);
            const editor = new WorkbenchEditorStore({ item: item, modified: false, valid: true, ...initial });
            this._subscriptions.set(
                editor,
                editor.onStateChange(() => this.notifyStateChange(new Set(["editors"]))),
            );
            editors.set(id, editor);
        }

        this.state = { editors, current: id };
    }

    removeEditor(id: string) {
        let { current, editors } = this.state;

        const editor = editors.get(id);

        if (editor) {
            this._subscriptions.get(editor)?.dispose();
            this._subscriptions.delete(editor);
        }

        editors.delete(id);

        if (current === id) {
            current = null;
        }

        this.state = { editors, current };
    }
}

type WorkbenchEditorSetControllerConfig<T = unknown> = {
    id(item: T): string;
    tabName(item: T): string;
};

export class WorkbenchEditorSetController<T = unknown> implements ReactiveController {
    constructor(
        public readonly host: ReactiveControllerHost & HTMLElement,
        public readonly adapter: WorkbenchEditorSetControllerConfig<T>,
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

    public readonly store = new WorkbenchEditorSetStore<T>();

    public get state(): Readonly<WorkbenchEditorSetState<T>> {
        return this.store.state;
    }

    get current(): WorkbenchEditorStore<T> | null {
        return this.store.getCurrentEditor() ?? null;
    }

    /* Actions */

    open(item: T | null, initial?: Partial<WorkbenchEditorState<T>>) {
        if (!item) {
            return;
        }

        const id = this.adapter.id(item);

        this.store.addEditor(id, item, initial);
    }

    async close(item: T | string | null, force: boolean = false) {
        if (!item) {
            return;
        }

        if (!isString(item)) {
            item = this.adapter.id(item);
        }

        const editor = this.store.state.editors.get(item);

        if (editor?.state.modified) {
            if (!(await confirmUnsavedChanges())) {
                return false;
            }
        }

        this.store.removeEditor(item);

        return true;
    }

    deselect() {
        this.store.clearCurrentEditor();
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
        void this.close(tab.value).then((didClose) => {
            if (!didClose) {
                return;
            }

            if (tab.selected) {
                this.store.state = { current: next?.value ?? null };
            }
        });
    };

    private _handleTabChange = ({ tab }: TabChangeEvent) => {
        this.store.state = { current: tab?.value ?? null };
    };

    private _handleEditorClose = (e: WorkbenchEditorCloseEvent) => {
        void this.close(this.state.current);
    };
}
