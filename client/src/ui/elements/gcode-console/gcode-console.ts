/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { html } from "lit";
import { customElement, query } from "lit/decorators.js";
import { getGlimmer } from "../../../core/globals";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import "../console-output/console-output";
import type { GlConsoleOutput } from "../console-output/console-output";
import styles from "./gcode-console.styles";

@customElement("gl-gcode-console")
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
            result = await getGlimmer().rpc.machine.gcode(gcode);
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
                <sl-input name="gcode" size="large" placeholder="Enter G-code"></sl-input>
                <sl-button type="submit" size="large" variant="primary">Send</sl-button>
            </form>
        `;
    }
}
