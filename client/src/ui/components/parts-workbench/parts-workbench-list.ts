/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { projectStore, type PartDefn, type ProjectState, type ScriptDefn } from "@glimmer/core/project";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { GlButton } from "@glimmer/ui/elements";
import { GlimmerElement } from "@glimmer/ui/internals";
import tableStyles from "@glimmer/ui/internals/table.styles";
import "../../elements/layout";
import "../../elements/workbench";
import "../debug";
import styles from "./parts-workbench-list.styles";

export class PartActionEvent extends Event {
    constructor(
        public readonly action: string,
        public readonly ulid: string,
        public readonly part: PartDefn | null,
    ) {
        super("--part-action", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

@element
export class GlPartsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore(projectStore)
    private _project?: ProjectState;

    private _renderTable(headers: string[], body: unknown) {
        return html`<table class="is-full-width">
            <thead>
                <tr>
                    ${headers.map((h) => html`<th>${h}</th>`)}
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    private _renderTableRow(...items: unknown[]) {
        return html`<tr>
            ${items.map((i) => html`<td>${i}</td>`)}
        </tr>`;
    }

    override render() {
        const defns = this._project?.part_defns;

        if (!defns) {
            return nothing;
        }

        const parts_entries = Object.values(defns).map((partDefn) => {
            const dims = partDefn.dimensions;
            const script = projectStore.resolve<ScriptDefn>(partDefn.bottom_vision_script);
            return this._renderTableRow(
                html`<strong>${partDefn.name}</strong><br />${partDefn.description}`,
                html`${partDefn.package}<br /><code>${dims.x}×${dims.y}×${dims.z} mm</code>`,
                partDefn.part_no,
                html`<span class="ref">${script?.name ?? "None"}</span>`,
                html` <gl-button-group spacing="2">
                    <gl-button data-part-ulid=${partDefn.ulid} action icon="edit"></gl-button>
                    <gl-button data-part-ulid=${partDefn.ulid} action variant="secondary" icon="copy_all"></gl-button>
                    <gl-button data-part-ulid=${partDefn.ulid} action variant="danger" icon="delete"></gl-button>
                </gl-button-group>`,
            );
        });

        return html`<div @click=${this._handleTableClick}>
            ${this._renderTable(["Name", "Package", "Part #", "Vision", ""], parts_entries)}
        </div>`;
    }

    private _handleTableClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return e instanceof GlButton;
        }) as GlButton | null;

        const ulid = target?.dataset?.["partUlid"];

        if (!ulid) {
            return;
        }

        const part = this._project?.part_defns[ulid] ?? null;

        this.dispatchEvent(new PartActionEvent(target.name, ulid, part));
    }
}
