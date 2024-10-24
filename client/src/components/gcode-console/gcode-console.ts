/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isString } from "@glimmer/common/types";
import { GlimmerElement, type GlConsoleOutput } from "@glimmer/elements";
import { element, html, query } from "@glimmer/lit";
import { machineioStore } from "@glimmer/stores/machineio";
import styles from "./gcode-console.styles";

@element
export class GlGcodeConsole extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @query("form")
    private _form!: HTMLFormElement;

    @query("gl-console-output")
    private _output!: GlConsoleOutput;

    private async _onSubmit(e: SubmitEvent) {
        e.preventDefault();
        const data = new FormData(this._form);
        const gcode = data.get("gcode");

        if (!gcode || !isString(gcode)) {
            return;
        }

        this._form.reset();
        this._output.innerText += `> ${gcode}\n`;
        this._output.scrollToBottom();

        let result: string;
        try {
            const { send } = machineioStore.get();
            result = await send(gcode);
        } catch (err) {
            if (err instanceof Error) {
                result = `${err.name}: ${err.message}`;
            } else {
                throw err;
            }
        }

        if (!result) {
            result = "ok";
        }

        this._output.innerText += `${result}\n`;
        this._output.scrollToBottom();
    }

    override render() {
        return html`
            <form @submit=${this._onSubmit}>
                <gl-console-output></gl-console-output>
                <gl-button-group spacing="none">
                    <gl-text-field name="gcode" placeholder="Enter G-code"></gl-text-field>
                    <gl-button type="submit">Send</gl-button>
                </gl-button-group>
            </form>
        `;
    }
}
