/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "@glimmer/common/async";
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

    // TODO: This should probably be put into the EditorStore/EditorState, so that we can prevent things like the tab
    // from being closed during pending operations.
    pending: boolean = false;

    get store(): EditorStore<T> | null {
        return this.options.getStore() ?? null;
    }

    get state(): EditorState<T> | null {
        return this.store?.state ?? null;
    }

    get item(): T | null {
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

    async submit() {
        this.pending = true;
        this.host.requestUpdate();

        try {
            const { store } = this;
            if (!store) {
                return;
            }

            this.requestUpdate();

            const shouldClose = await this._dispatchSubmit(store.state);
            if (shouldClose) {
                this.close(true);
            }
        } finally {
            this.pending = false;
            this.host.requestUpdate();
        }
    }

    close(force: boolean = false) {
        this.host.dispatchEvent(new EditorCloseEvent(force));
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
        void this.submit();
    };

    /* Lifecycle callbacks */

    hostConnected(): void {}

    /* Internal event dispatchers */

    private _dispatchChange(state: EditorState<T>): void {
        this.host.dispatchEvent(new EditorChangeEvent(state));
    }

    private async _dispatchSubmit(state: EditorState<T>): Promise<boolean> {
        const p = new DeferredPromise<boolean>();
        this.host.dispatchEvent(new EditorSubmitEvent(state, p));
        return await p;
    }
}
