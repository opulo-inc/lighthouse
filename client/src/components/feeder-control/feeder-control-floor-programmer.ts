/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement, GlTextField } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { floorProgrammerStore } from "@glimmer/stores/photon-floor-programmer";
import styles from "./feeder-control-floor-programmer.styles";

@element
export class GlFeederControlFloorProgrammer extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _store = useStore(this, floorProgrammerStore);

    @query("form")
    _form!: HTMLFormElement;

    @query('[name="address"]')
    _addressInput!: GlTextField;

    override render() {
        const { result, error, foundUuid, searching, programming } = this._store.get();

        const message =
            result || error
                ? html`<gl-message variant="${error ? "danger" : "success"}">
                      ${result ?? error}<br />
                      <code>${result ? error : nothing}</code>
                  </gl-message>`
                : nothing;

        return html`<gl-panel>
            <div slot="header">Floor programmer</div>
            <form @submit=${this._handleSubmit}>
                <gl-stack spacing="7">
                    <gl-button-group>
                        <gl-text-field
                            label="Remove all feeders from your machine, then place a single feeder onto the floor you want to
                        program. Once in place, click the find button."
                            name="uuid"
                            readonly
                            value=${foundUuid ?? ""}>
                        </gl-text-field>
                        <gl-button ?loading=${searching} @click=${this._handleFind}>Find</gl-button>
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
                        <gl-button type="submit" ?loading=${programming} ?disabled=${!foundUuid}> Program </gl-button>
                    </gl-button-group>
                    ${message}
                </gl-stack>
            </form>
        </gl-panel>`;
    }

    private async _handleFind() {
        await floorProgrammerStore.get().startSearch();
    }

    private async _handleSubmit(e: Event) {
        e.preventDefault();
        const addr = this._addressInput.valueAsNumber;
        if (!addr) {
            return;
        }

        await floorProgrammerStore.get().saveAddress(addr);

        this._form.reset();
    }
}
