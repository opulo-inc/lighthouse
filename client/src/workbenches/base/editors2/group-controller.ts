/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements";
import { html, ReactiveElement, type ReactiveController } from "@glimmer/lit";
import { confirmUnsavedChanges } from "..";
import { type EditorGroupStore } from "./group-store";

export class EditorGroupController<T> implements ReactiveController {
    constructor(
        public readonly host: ReactiveElement,
        public readonly editorGroupStore: EditorGroupStore<T>,
    ) {
        host.addController(this);
    }

    hostConnected(): void {}

    /* Actions */

    async close(id: string, next?: string | null) {
        const { getEditor, removeEditor, setCurrentEditor } = this.editorGroupStore.get();

        const editor = getEditor(id);
        if (!editor) {
            return;
        }

        if (editor.modified && !(await confirmUnsavedChanges())) {
            return;
        }

        removeEditor(editor);

        if (next) {
            setCurrentEditor(next);
        }
    }

    open(id?: string | null) {
        const { setCurrentEditor } = this.editorGroupStore.get();
        setCurrentEditor(id ?? null);
    }

    /* Rendering */

    render(options: { tabName: (item: T) => string }) {
        const { currentEditor, editors } = this.editorGroupStore.get();

        const tabs = [];

        for (const editor of Object.values(editors)) {
            const { item, id, modified } = editor;
            if (!item) {
                continue;
            }

            const name = options.tabName(item as T);

            tabs.push(
                html`<gl-dynamic-tab
                    icon="memory"
                    value=${editor.id}
                    ?selected=${id === currentEditor}
                    ?modified=${modified}>
                    ${name || "Untitled"}
                </gl-dynamic-tab>`,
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

        const {
            tab: { selected, value },
            next,
        } = e;

        const openNext = selected ? next?.value : null;

        void this.close(value, openNext);
    };

    private _handleTabChange = (e: TabChangeEvent) => {
        e.stopPropagation();
        this.open(e.tab?.value);
    };
}
