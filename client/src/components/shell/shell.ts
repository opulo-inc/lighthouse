/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { element, html } from "@glimmer/lit";
import styles from "./shell.styles";

import "@glimmer/elements/activity-bar";
import "@glimmer/elements/icon";
import "@glimmer/elements/status-bar";
import "@glimmer/elements/title-bar";

@element
export class GlShell extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`<slot name="title-bar"></slot>
            <slot name="activity-bar"></slot>
            <slot name="status-bar"></slot>
            <main>
                <slot name="main"></slot>
            </main>`;
    }
}
