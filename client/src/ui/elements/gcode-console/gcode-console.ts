/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, query } from "@glimmer/base/lit";
import { machineStore } from "@glimmer/core";
import { GlimmerElement } from "@glimmer/ui/internals";
import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import type { GlConsoleOutput } from "../console-output";
import "../shoelace";
import { formControlsStyles } from "../shoelace";
import styles from "./gcode-console.styles";

@customElement("gl-gcode-console")
export class GlGcodeConsole extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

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
                <div class="input-with-button gapless">
                    <sl-input name="gcode" placeholder="Enter G-code"></sl-input>
                    <sl-button type="submit" variant="primary">Send</sl-button>
                </div>
            </form>
        `;
    }
}
