/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./shell.styles";

import "../../elements/activity-bar";
import "../../elements/icon";
import "../../elements/status-bar";
import "../../elements/title-bar";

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
