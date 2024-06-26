/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type ReactiveController, ReactiveElement } from "@glimmer/lit";
import { spreadEvents } from "@glimmer/lit/spread-events";
import type { EditorState, EditorStore } from "./editor";
import { EditorChangeEvent, EditorCloseEvent, EditorSubmitEvent } from "./events";

export interface IEditorHost<T extends object> {
    store?: EditorStore<T>;
    editorUpdateCallback(): void;
}

export type EditorControllerOptions<T extends object> = {
    getStore(): EditorStore<T> | null | undefined;
    updateState(state: EditorState<T>): Partial<EditorState<Partial<T>>>;
};

export class EditorController<T extends object> implements ReactiveController {
    constructor(
        public readonly host: ReactiveElement,
        public readonly options: EditorControllerOptions<T>,
    ) {
        host.addController(this);
    }

    public get store(): EditorStore<T> | null {
        return this.options.getStore() ?? null;
    }

    public get state(): EditorState<T> | null {
        return this.store?.state ?? null;
    }

    public get item(): T | null {
        return this.store?.state.item ?? null;
    }

    /* Actions */

    update(item: Partial<T>, valid: boolean) {
        const { store } = this;
        if (!store) {
            return;
        }

        store.state = {
            item: { ...store.state.item, ...item },
            modified: true,
            valid,
        };

        this._dispatchChange(store.state);
    }

    submit() {
        const { store } = this;
        if (!store) {
            return;
        }

        this.requestUpdate();

        if (this._dispatchSubmit(store.state)) {
            store.state = { modified: false };
            this.close();
        }
    }

    close() {
        this.host.dispatchEvent(new EditorCloseEvent());
    }

    requestUpdate() {
        const currentState = this.state;
        if (!currentState) {
            return;
        }

        const { item, valid } = { ...currentState, ...this.options.updateState(currentState) };
        this.update(item, valid);
    }

    /* Event handlers */

    formEventHandlers() {
        return spreadEvents({ submit: this.handleSubmit, change: this.handleChange });
    }

    handleChange = (e: Event) => {
        this.requestUpdate();
    };

    handleCancel = (e: Event) => {
        this.close();
    };

    handleSubmit = (e: Event) => {
        e.preventDefault();
        this.submit();
    };

    /* Lifecycle callbacks */

    hostConnected(): void {}

    /* Internal event dispatchers */

    private _dispatchChange(state: EditorState<T>): void {
        this.host.dispatchEvent(new EditorChangeEvent(state));
    }

    private _dispatchSubmit(state: EditorState<T>): boolean {
        return this.host.dispatchEvent(new EditorSubmitEvent(state));
    }
}
