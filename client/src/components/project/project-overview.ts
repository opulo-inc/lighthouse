/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, useStore } from "@glimmer/lit";
import { projectStore } from "@glimmer/stores/project";
import "../debug";
import styles from "./project-overview.styles";

@element
export class GlProjectOverview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    private _project = projectStore;

    override render() {
        return html`<gl-debug-show-object .object=${this._project.state}></gl-debug-show-object>`;
    }
}
