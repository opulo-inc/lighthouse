/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements";
import { html, type ReactiveController, ReactiveElement } from "@glimmer/lit";
import { type EditorState } from "./editor";
import { EditorGroupPlugin, type EditorGroupPluginState } from "./editor-group";
import type { EditorCloseEvent } from "./events";
import { confirmUnsavedChanges } from "./helpers";

export class EditorGroupController<
    EditorStateType extends EditorState<ItemType>,
    ItemType extends object = EditorStateType["item"],
> implements ReactiveController
{
    constructor(
        public readonly host: ReactiveElement,
        public readonly plugin: EditorGroupPlugin<EditorStateType, ItemType>,
    ) {
        host.addController(this);
    }

    private _subscription?: IDisposable;

    hostConnected(): void {
        // By listening on the renderRoot and calling e.stopPropagation, we can nest editor groups without their events
        // "leaking" up to the parent group.
        this.host.renderRoot.addEventListener("--workbench-editor-close", this._handleEditorClose as EventListener);
    }

    hostDisconnected(): void {
        this._subscription?.dispose();
        this.host.renderRoot.removeEventListener("--workbench-editor-close", this._handleEditorClose as EventListener);
    }

    /* State */

    public get state(): Readonly<EditorGroupPluginState<EditorStateType>> {
        return this.plugin.state;
    }

    get current(): EditorStateType | null {
        return this.plugin.getCurrentEditor() ?? null;
    }

    /* Actions */

    open(item: ItemType) {
        this.plugin.addEditor(item);
    }

    openNew() {
        this.plugin.addEditor();
    }

    async close(id: string, force: boolean = false) {
        const editor = this.plugin.getEditor(id);
        if (!editor) {
            return;
        }

        if (!force && editor.modified) {
            if (!(await confirmUnsavedChanges())) {
                return false;
            }
        }

        this.plugin.removeEditor(editor.id);

        return true;
    }

    deselect() {
        this.plugin.setCurrentEditor(null);
    }

    /* Rendering */

    renderTabs(options: { tabName: (item: ItemType) => string }) {
        const { current, editors } = this.state;

        const tabs = [];

        for (const editor of editors.values()) {
            const { item, id, modified } = editor;
            const name = options.tabName(item);

            tabs.push(
                html`<gl-dynamic-tab value=${editor.id} icon="memory" ?selected=${id === current} ?modified=${modified}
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
                this.plugin.setCurrentEditor(next?.value ?? null);
            }
        });
    };

    private _handleTabChange = (e: TabChangeEvent) => {
        e.stopPropagation();
        this.plugin.setCurrentEditor(e.tab?.value ?? null);
    };

    private _handleEditorClose = (e: EditorCloseEvent) => {
        e.stopPropagation();
        if (this.state.current) {
            void this.close(this.state.current, e.force);
        }
    };
}
