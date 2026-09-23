/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { showOpenFilePicker } from "@glimmer/common/dom/file-picker";
import { downloadText } from "@glimmer/common/download";
import { watch } from "@glimmer/common/yrsa";
import { ButtonClickEvent, GlimmerElement, confirm, prompt } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import { Path } from "@glimmer/common/path";
import { actions as appActions } from "../stores/app";
import { actions, store } from "./store";

@element
export class DfManageJobs extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles];

    @watch(store.leaves.items)
    accessor _items!: string[];

    override render() {
        const { _items } = this;

        return html`<gl-tab-group>
            <gl-workbench-header>
                <span slot="title">Jobs</span>
                <gl-button slot="actions" variant="accent" quiet icon="refresh" @click=${this._handleReloadConfigClick}>
                    Reload Config
                </gl-button>
                <gl-button slot="actions" variant="primary" icon="upload_file" @click=${this._handleImportClick}>
                    Import
                </gl-button>
            </gl-workbench-header>
            <gl-stack grow="1" padding="3" spacing="5"> ${this._renderJobsTable(_items)} </gl-stack>
        </gl-tab-group>`;
    }

    private _handleReloadConfigClick = async () => {
        await appActions.reloadConfig();
    };

    private _handleImportClick = async () => {
        const files = await showOpenFilePicker({ accept: ".toml,.pos" });
        for (const file of files) {
            const path = new Path(file.name);
            const name = path.stem;
            const text = await file.text();

            switch (path.suffix) {
                case ".toml":
                    await actions.importToml(name, text);
                    break;
                case ".pos":
                    await actions.importPos(name, text);
                    break;
                default:
                    console.error("Unsupported file type:", path.name);
            }
        }
    };

    private _renderJobsTable(items: string[]) {
        const rows = items.map((name) => {
            return html` <tr class="job">
                <td>${name}</td>
                <td align="right">
                    <gl-button-group spacing="1">
                        <gl-button
                            title="Delete"
                            action
                            variant="danger"
                            data-job-name="${name}"
                            name="job.delete"
                            icon="delete"></gl-button>
                        <gl-button
                            title="Rename"
                            action
                            variant="primary"
                            data-job-name="${name}"
                            name="job.rename"
                            icon="save_as"></gl-button>
                        <gl-button
                            title="Duplicate"
                            action
                            variant="primary"
                            data-job-name="${name}"
                            name="job.duplicate"
                            icon="file_copy"></gl-button>
                        <gl-button
                            title="Export"
                            action
                            variant="primary"
                            data-job-name="${name}"
                            name="job.export"
                            icon="download"></gl-button>
                        <gl-button
                            title="Load"
                            action
                            variant="accent"
                            data-job-name="${name}"
                            name="job.load"
                            icon="file_open"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return html`<table class="is-full-width" @--button-click=${this._handleTableAction}>
            <tbody>
                <tr>
                    <th scope="rowgroup">Name</th>
                    <th scope="rowgroup" align="right"></th>
                </tr>
                ${rows}
            </tbody>
        </table>`;
    }

    private async _handleTableAction({
        source: {
            name: action,
            dataset: { jobName },
        },
    }: ButtonClickEvent) {
        if (!jobName) return;
        switch (action) {
            case "job.load":
                await appActions.loadJob(jobName);
                break;
            case "job.delete":
                if (
                    await confirm(`Are you sure you want to permanently delete ${jobName}?`, {
                        icon: "warning",
                        confirmVariant: "danger",
                        confirmText: "Delete",
                    })
                ) {
                    await actions.delete(jobName);
                }
                break;
            case "job.rename":
                {
                    const result = await prompt(
                        html`
                            <gl-field label="Enter a new name for ${jobName}:">
                                <gl-text-input name="name" value="${jobName}"></gl-text-input>
                            </gl-field>
                        `,
                        {
                            label: "Rename job",
                            submitText: "Rename",
                        },
                    );
                    if (result.outcome === "submit") {
                        const newName = result.formData["name"] as string;
                        if (newName) {
                            await actions.rename(jobName, newName);
                        }
                    }
                }
                break;
            case "job.duplicate":
                {
                    const result = await prompt(
                        html`
                            <gl-field label="Enter a new name:">
                                <gl-text-input name="name" value="${jobName}-copy"></gl-text-input>
                            </gl-field>
                        `,
                        {
                            label: "Duplicate job",
                            submitText: "Duplicate",
                        },
                    );
                    if (result.outcome === "submit") {
                        const newName = result.formData["name"] as string;
                        if (newName) {
                            await actions.duplicate(jobName, newName);
                        }
                    }
                }
                break;
            case "job.export":
                {
                    const result = await actions.exportToml(jobName);
                    downloadText(result, `${jobName}.toml`, "application/toml");
                }
                break;
        }
    }
}
