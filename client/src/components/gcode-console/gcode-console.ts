/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/button";
import type { GlConsoleOutput } from "@glimmer/elements/console-output";
import "@glimmer/elements/text-field";
import { element, html, query } from "@glimmer/lit";
import { machineStore } from "@glimmer/stores";
import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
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
        const data = serialize(this._form);
        const gcode = data["gcode"] as string;

        if (!gcode) {
            return;
        }

        this._form.reset();
        this._output.innerText += `> ${gcode}\n`;
        this._output.scrollToBottom();

        let result: string;
        try {
            result = await machineStore.gcode(gcode);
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
