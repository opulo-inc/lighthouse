/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/layout";
import "@glimmer/elements/shoelace";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type ProjectState } from "@glimmer/stores/project";
import "../debug";
import styles from "./project-overview.styles";

@element
export class GlProjectOverview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(projectStore)
    private _project?: ProjectState;

    override render() {
        if (!this._project) {
            return nothing;
        }

        return html`<gl-debug-show-object .object=${this._project}></gl-debug-show-object>`;
    }
}
