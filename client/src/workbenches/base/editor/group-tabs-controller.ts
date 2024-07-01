/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements";
import { html, type ReactiveController, ReactiveElement } from "@glimmer/lit";
import { confirmUnsavedChanges } from "../helpers";
import { EditorGroupPlugin, type EditorGroupPluginState } from "./group-plugin";
import { type EditorState } from "./state";

// TODO: This could maybe just be an element?? provided it can work without
// the generics.
export class EditorGroupTabsController<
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

    hostConnected(): void {}

    /* State */

    get state(): Readonly<EditorGroupPluginState<EditorStateType>> {
        return this.plugin.state;
    }

    /* Actions */

    async close(id: string, force: boolean = false) {
        const editor = this.plugin.getEditor(id);
        if (!editor) {
            return false;
        }

        const prompter = force ? undefined : confirmUnsavedChanges;

        return await this.plugin.closeEditorWithPrompt(editor, prompter);
    }

    /* Rendering */

    render(options: { tabName: (item: ItemType) => string }) {
        const { current, editors } = this.state;

        const tabs = [];

        for (const editor of editors.values()) {
            const { item, id, modified } = editor;
            const name = options.tabName(item);

            tabs.push(
                html`<gl-dynamic-tab icon="memory" value=${editor.id} ?selected=${id === current} ?modified=${modified}>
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

        // Capture early, since the async call below can happen after the tab is modified by lit updating the
        // element.
        const {
            tab: { selected, value },
            next,
        } = e;

        void this.close(value).then((didClose) => {
            if (didClose && selected) {
                this.plugin.currentEditorId = next?.value ?? null;
            }
        });
    };

    private _handleTabChange = (e: TabChangeEvent) => {
        e.stopPropagation();
        this.plugin.currentEditorId = e.tab?.value ?? null;
    };
}
