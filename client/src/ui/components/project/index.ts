/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { element, html, useStore } from "@glimmer/base/lit";
import { ProjectStore, projectStore } from "@glimmer/core/project";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../debug";

@element
export class GlProjectDemo extends GlimmerElement {
    @useStore(projectStore)
    private _project?: ProjectStore;

    override render() {
        return html`<gl-debug-show-object .object=${this._project}></gl-debug-show-object>`;
    }
}
