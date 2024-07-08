/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html, ReactiveElement, type ReactiveController } from "@glimmer/lit";
import { spreadEvents } from "@glimmer/lit/spread-events";
import { confirmUnsavedChanges } from "..";
import { type EditorStore } from "./editor-store";

export type EditorControllerCallbacks<T> = {
    /** Called when the controller needs to update the editor's state from the UI, should return the modified item and whether the item is valid */
    produceItem(item: T): { item: Partial<T>; valid: boolean };
    /** Called when the editor is saved, should persist the data */
    handleSave(item: T): void | Promise<void>;
};

export class EditorController<T> implements ReactiveController {
    constructor(
        public readonly host: ReactiveElement,
        public readonly store: EditorStore<T>,
        public readonly callbacks: EditorControllerCallbacks<T>,
    ) {
        host.addController(this);
    }

    hostConnected(): void {}

    get() {
        return this.store.get();
    }

    get item(): T | null {
        return this.get().item;
    }

    /* Private helpers */

    private _updateStateFromUI() {
        if (!this.item) {
            return;
        }
        const { item, valid } = this.callbacks.produceItem(this.item);
        this.update(item, valid);
        return valid;
    }

    /* Actions */

    update(item: Partial<T>, valid?: boolean) {
        this.get().updateItem(item, valid ?? false);
    }

    async save(close: boolean = true) {
        const { setPending } = this.get();

        setPending(true);

        try {
            const isValid = this._updateStateFromUI();

            if (isValid && this.item) {
                await this.callbacks.handleSave(this.item);
                if (close) {
                    void this.close(false);
                }
            }
        } finally {
            setPending(false);
        }
    }

    async close(prompt: boolean = true) {
        const { item, modified, close } = this.get();

        if (!item) {
            return;
        }

        if (prompt && modified && !(await confirmUnsavedChanges())) {
            return;
        }

        close();
    }

    /* Host-side event handlers & helpers */

    formEventHandlers() {
        return spreadEvents({ submit: this.handleSubmit, change: this.handleChange });
    }

    handleChange = (e: Event) => {
        this._updateStateFromUI();
    };

    handleCancel = (e: Event) => {
        void this.close();
    };

    handleSubmit = (e: Event) => {
        e.preventDefault();
        void this.save();
    };

    /* Render helpers */

    renderCancelButton() {
        const { pending } = this.get();
        return html`<gl-button variant="secondary" ?inert=${pending} @click=${this.handleCancel}>Cancel</gl-button>`;
    }

    renderSaveButton() {
        const { pending } = this.get();
        return html`<gl-button type="submit" ?inert=${pending} ?loading=${pending}>Save</gl-button>`;
    }
}
