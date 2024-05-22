/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { CallError } from "@glimmer/base/jsonrpc";
import { customElement, html, nothing, query, state } from "@glimmer/base/lit";
import { photonStore } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/button";
import "../../elements/layout";
import "../../elements/shoelace";
import "../../elements/text-field";
import styles from "./feeder-control-floor-programmer.styles";

@customElement("gl-feeder-control-floor-programmer")
export class GlFeederControlFloorProgrammer extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @state()
    _foundUuid: string | undefined = undefined;

    @state()
    _finding: boolean = false;

    @state()
    _programming: boolean = false;

    @state()
    _result: string | undefined;

    @state()
    _error: string | undefined;

    @query("form")
    _form!: HTMLFormElement;

    override render() {
        const result = this._result
            ? html`<sl-alert variant="${this._error ? "danger" : "success"}" open>
                  <gl-icon slot="icon">${this._error ? "cancel" : "check"}</gl-icon>
                  ${this._result}<br />
                  <code>${this._error}</code>
              </sl-alert>`
            : nothing;

        return html`<sl-card>
            <div slot="header">Floor programmer</div>
            <form @submit=${this._handleSubmit}>
                <gl-stack spacing="7">
                    <gl-button-group>
                        <gl-text-field
                            label="Remove all feeders from your machine, then place a single feeder onto the floor you want to
                        program. Once in place, click the find button."
                            name="uuid"
                            readonly
                            value=${this._foundUuid ?? ""}>
                        </gl-text-field>
                        <gl-button ?loading=${this._finding} @click=${this._handleFind}>Find</gl-button>
                    </gl-button-group>
                    <gl-button-group>
                        <gl-text-field
                            label="Once found, enter the floor number and click program."
                            name="address"
                            type="number"
                            required
                            min="1"
                            max="50"
                            step="1"
                            requiredIndicator=""
                            autocomplete="off"></gl-text-field>
                        <gl-button type="submit" ?loading=${this._programming} ?disabled=${!this._foundUuid}>
                            Program
                        </gl-button>
                    </gl-button-group>
                    ${result}
                </gl-stack>
            </form>
        </sl-card>`;
    }

    private async _handleFind() {
        this._foundUuid = undefined;
        this._finding = true;
        this._result = undefined;
        this._error = undefined;

        try {
            this._foundUuid = (await photonStore.findUninitialized()) ?? undefined;
        } finally {
            this._finding = false;
        }
    }

    private async _handleSubmit(e: Event) {
        e.preventDefault();
        const formData = new FormData(this._form);
        const uuid = formData.get("uuid") as string;
        const addr = parseInt(formData.get("address") as string, 10);

        if (!uuid || !addr) {
            return;
        }

        this._programming = true;
        this._error = undefined;

        try {
            await photonStore.programFloorAddress(uuid, addr);
            this._result = `Programmed floor ${addr}`;
        } catch (err) {
            this._result = `Failed to program floor ${addr}`;
            if (err instanceof CallError) {
                this._error = err.message;
            } else {
                throw err;
            }
        } finally {
            this._programming = false;
            this._foundUuid = undefined;
            this._form.reset();
        }
    }
}
