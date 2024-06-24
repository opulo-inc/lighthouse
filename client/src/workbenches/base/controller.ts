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
import type { WorkbenchEditorChangeEvent, WorkbenchEditorCloseEvent } from "./events";
import { confirmUnsavedChanges } from "./helpers";

export type IWorkbenchEditorState<T = unknown> = {
    item: T;
    valid: boolean;
    modified: boolean;
};

type IWorkbenchEditorsStateMap<T = unknown> = Map<string, IWorkbenchEditorState<T>>;

export type IWorkbenchEditorsState<T> = {
    editors: IWorkbenchEditorsStateMap<T>;
    current: string | null;
};

export class WorkbenchEditorStore<T> extends Store<IWorkbenchEditorsState<T>> {
    constructor(initialState?: Partial<IWorkbenchEditorsState<T>>) {
        super({
            editors: new Map<string, IWorkbenchEditorState<T>>(),
            current: null,
            ...initialState,
        });
    }
}

export type IWorkbenchEditorControllerConfig<T = unknown> = {
    id(item: T): string;
    tabName(item: T): string;
};

export class WorkbenchEditorsController<T = unknown> implements ReactiveController {
    constructor(
        public readonly host: ReactiveControllerHost & HTMLElement,
        public readonly adapter: IWorkbenchEditorControllerConfig<T>,
    ) {
        host.addController(this);
    }

    private _subscription?: IDisposable;

    hostConnected(): void {
        this._subscription = this.store.onStateChange(() => {
            this.host.requestUpdate();
        });
        this.host.addEventListener("--workbench-editor-change", this._handleEditorChange);
        this.host.addEventListener("--workbench-editor-close", this._handleEditorClose);
    }

    hostDisconnected(): void {
        this._subscription?.dispose();
        this.host.removeEventListener("--workbench-editor-change", this._handleEditorChange);
        this.host.removeEventListener("--workbench-editor-close", this._handleEditorClose);
    }

    /* State */

    public readonly store = new WorkbenchEditorStore<T>();

    public get state(): Readonly<IWorkbenchEditorsState<T>> {
        return this.store.state;
    }

    get current(): IWorkbenchEditorState<T> | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
    }

    /* Actions */

    open(item: T | null, initial?: Partial<IWorkbenchEditorState<T>>) {
        const { editors } = this.state;

        if (!item) {
            return;
        }

        const id = this.adapter.id(item);

        if (!editors.has(id)) {
            editors.set(id, { item: { ...item }, modified: false, valid: true, ...initial });
        }

        this.store.state = { editors, current: id };
    }

    close(item: T | string | null) {
        let { current, editors } = this.state;

        if (item == null) {
            return;
        }

        if (!isString(item)) {
            item = this.adapter.id(item);
        }

        editors.delete(item);

        if (current === item) {
            current = null;
        }

        this.store.state = { editors, current };
    }

    deselect() {
        this.store.state = { current: null };
    }

    /* Rendering */

    renderTabs() {
        const { current, editors } = this.state;

        const tabs = [];

        for (const editor of editors.values()) {
            const id = this.adapter.id(editor.item);
            const name = this.adapter.tabName(editor.item);
            tabs.push(
                html`<gl-dynamic-tab value=${id} icon="memory" ?selected=${id === current} ?modified=${editor.modified}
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

    private _handleTabClose = async ({ tab, next }: TabCloseEvent) => {
        if (tab.modified && !(await confirmUnsavedChanges())) {
            return;
        }

        if (tab.selected) {
            this.store.state = { current: next?.value ?? null };
        }

        this.close(tab.value);
    };

    private _handleTabChange = ({ tab }: TabChangeEvent) => {
        this.store.state = { current: tab?.value ?? null };
    };

    private _handleEditorChange = (e: WorkbenchEditorChangeEvent) => {
        this.host.requestUpdate();
    };

    private _handleEditorClose = (e: WorkbenchEditorCloseEvent) => {
        this.close(this.state.current);
    };
}
