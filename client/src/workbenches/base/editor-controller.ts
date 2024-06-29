/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type ReactiveController, ReactiveElement } from "@glimmer/lit";
import { spreadEvents } from "@glimmer/lit/spread-events";
import type { EditorState } from "./editor";
import { EditorChangeEvent, EditorCloseEvent, EditorSavedEvent } from "./events";

export type EditorControllerActions<T extends object> = {
    getState(): EditorState<T> | null | undefined;
    setState(state: EditorState<T>): void;
    updateState(state: EditorState<T>): Partial<EditorState<T>>;
    save(state: EditorState<T>): void | Promise<void>;
};

export class EditorController<T extends object> implements ReactiveController {
    constructor(
        public readonly host: ReactiveElement,
        public readonly actions: EditorControllerActions<T>,
    ) {
        host.addController(this);
    }

    get state(): EditorState<T> | null {
        return this.actions.getState() ?? null;
    }

    set state(value: Partial<EditorState<T>>) {
        const { state } = this;
        if (!state) {
            return;
        }

        this.actions.setState({ ...state, ...value });
    }

    get item(): T | null {
        return this.state?.item ?? null;
    }

    get pending(): boolean {
        return this.state?.pending ?? false;
    }

    /* Actions */

    update(newItem: Partial<T>, valid?: boolean) {
        const { state } = this;
        if (!state) {
            return;
        }

        this.state = {
            item: { ...state.item, ...newItem },
            modified: true,
            valid: valid ?? false,
        };

        this._dispatchChange(state);
    }

    async submit() {
        const { state } = this;
        if (!state) {
            return;
        }

        this.state = { pending: true };
        this.host.requestUpdate();

        try {
            this.requestUpdate();

            await this.actions.save(state);

            this.state = { modified: false };

            const shouldClose = this._dispatchSaved(state);
            if (shouldClose) {
                this.close(true);
            }
        } finally {
            this.state = { pending: false };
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

        const { item, valid } = { ...currentState, ...this.actions.updateState(currentState) };
        return this.update(item, valid);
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

    private _dispatchSaved(state: EditorState<T>): boolean {
        return this.host.dispatchEvent(new EditorSavedEvent(state));
    }
}
