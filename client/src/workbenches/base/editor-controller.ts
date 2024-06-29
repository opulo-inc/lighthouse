/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type ReactiveController, ReactiveElement } from "@glimmer/lit";
import { spreadEvents } from "@glimmer/lit/spread-events";
import type { EditorState } from "./editor";
import { EditorChangeEvent, EditorCloseEvent, EditorSavedEvent } from "./events";

export type EditorControllerActions<StateType extends EditorState<object>> = {
    getState(): StateType | null | undefined;
    setState(state: StateType): void;
    updateState(state: StateType): Partial<StateType>;
    save(state: StateType): void | Promise<void>;
};

export class EditorController<ItemType extends object> implements ReactiveController {
    constructor(
        public readonly host: ReactiveElement,
        public readonly actions: EditorControllerActions<EditorState<ItemType>>,
    ) {
        host.addController(this);
    }

    get state(): EditorState<ItemType> | null {
        return this.actions.getState() ?? null;
    }
    set state(value: Partial<EditorState<ItemType>>) {
        const { state } = this;
        if (!state) {
            return;
        }

        this.actions.setState({ ...state, ...value });
    }

    get item(): ItemType | null {
        return this.state?.item ?? null;
    }
    set item(value: Partial<ItemType> | null) {
        const item = this.item;
        if (!item) {
            return;
        }

        this.state = {
            item: { ...item, ...value },
        };
    }

    get pending(): boolean {
        return this.state?.pending ?? false;
    }

    /* Actions */

    update(newItem: Partial<ItemType>, valid?: boolean): EditorState<ItemType> | null {
        const { state } = this;
        if (!state) {
            return null;
        }

        this.state = {
            item: { ...state.item, ...newItem },
            modified: true,
            valid: valid ?? false,
        };

        this._dispatchChange(state);

        return this.state;
    }

    async submit() {
        if (!this.state) {
            return;
        }

        this.state = { pending: true };
        this.host.requestUpdate();

        try {
            const stateToSave = this.requestUpdate();
            if (!stateToSave) {
                return;
            }

            await this.actions.save(stateToSave);

            this.state = { modified: false };

            const shouldClose = this._dispatchSaved(stateToSave);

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
            return null;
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

    private _dispatchChange(state: EditorState<ItemType>): void {
        this.host.dispatchEvent(new EditorChangeEvent(state));
    }

    private _dispatchSaved(state: EditorState<ItemType>): boolean {
        return this.host.dispatchEvent(new EditorSavedEvent(state));
    }
}
