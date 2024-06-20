/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isString } from "@glimmer/common/types";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements/dynamic-tabs";
import { html, type ReactiveController, type ReactiveControllerHost } from "@glimmer/lit";
import type { WorkbenchEditorChangeEvent, WorkbenchEditorCloseEvent } from "./events";
import { confirmUnsavedChanges } from "./helpers";

export type IWorkbenchEditorState<T = unknown> = {
    item: T;
    valid: boolean;
    modified: boolean;
};

export type IWorkbenchEditorsState<T> = {
    editors: Map<string, IWorkbenchEditorState<T>>;
    current: string | null;
};

export type IWorkbenchEditorControllerConfig<T = unknown> = {
    id(item: T): string;
    tabName(item: T): string;
};

export class WorkbenchEditorsController<T = unknown> implements ReactiveController {
    public state: IWorkbenchEditorsState<T> = {
        editors: new Map(),
        current: null,
    };

    constructor(
        public readonly host: ReactiveControllerHost & HTMLElement,
        public readonly adapter: IWorkbenchEditorControllerConfig<T>,
    ) {
        host.addController(this);
    }

    hostConnected(): void {
        this.host.addEventListener("--workbench-editor-change", this._handleEditorChange);
        this.host.addEventListener("--workbench-editor-close", this._handleEditorClose);
    }

    hostDisconnected(): void {
        this.host.removeEventListener("--workbench-editor-change", this._handleEditorChange);
        this.host.removeEventListener("--workbench-editor-close", this._handleEditorClose);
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

        this.state.current = id;

        this.host.requestUpdate();
    }

    close(item: T | string | null) {
        const { current, editors } = this.state;

        if (item == null) {
            return;
        }

        if (!isString(item)) {
            item = this.adapter.id(item);
        }

        editors.delete(item);

        if (current === item) {
            this.state.current = null;
        }

        this.host.requestUpdate();
    }

    deselect() {
        this.state.current = null;
        this.host.requestUpdate();
    }

    get current(): IWorkbenchEditorState<T> | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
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
            this.state.current = next?.value ?? null;
        }

        this.close(tab.value);
    };

    private _handleTabChange = ({ tab }: TabChangeEvent) => {
        this.state.current = tab?.value ?? null;
        this.host.requestUpdate();
    };

    private _handleEditorChange = (e: WorkbenchEditorChangeEvent) => {
        this.host.requestUpdate();
    };

    private _handleEditorClose = (e: WorkbenchEditorCloseEvent) => {
        this.close(this.state.current);
    };
}
