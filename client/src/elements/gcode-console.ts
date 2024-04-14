/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { LitElement, css, html } from "lit";
import { customElement, query } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import "./console-output";
import "./shoelace";
import baseStyles from "./styles/base";
import type { GlConsoleOutput } from "./console-output";

@customElement("gl-gcode-console")
export class GlGcodeConsole extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
            }

            form {
                height: 100%;
                display: grid;
                grid-template-columns: 4fr 1fr;
                grid-template-rows: auto min-content;
            }

            gl-console-output {
                grid-area: span 1 / span 2;
            }
        `,
    ];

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
            result = await glimmer.rpc.machine.gcode(gcode);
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
                <sl-input
                    name="gcode"
                    size="large"
                    placeholder="Enter G-code"></sl-input>
                <sl-button type="submit" size="large" variant="primary"
                    >Send</sl-button
                >
            </form>
        `;
    }
}
