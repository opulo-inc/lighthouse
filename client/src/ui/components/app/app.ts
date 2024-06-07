/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LocationHashSource, RouteController, cache, css, element, html, query, useStore } from "@glimmer/base/lit";
import { connectionStore, type ConnectionState } from "@glimmer/core";
import designTokensStyles from "@glimmer/ui/design-tokens/design-tokens.styles";
import { GlimmerElement, glimmer } from "@glimmer/ui/internals";
import "../../elements/activity-bar";
import "../../elements/shoelace";
import { tabGroupStyles } from "../../elements/shoelace";
import "../../elements/status-bar";
import "../../elements/title-bar";
import "../../elements/workbench";
import "../connecting-to-host";
import "../debug";
import "../feeder-control";
import "../gcode-console";
import "../machine-control";
import "../project";
import "../shell";
import "../system-info";

import type { GlActivityBar } from "../../elements/activity-bar";
import appStyles from "./app.styles";

@element
export class GlApp extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        designTokensStyles,
        appStyles,
        tabGroupStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
            }
        `,
    ];

    protected _router = new RouteController(this);

    @useStore(connectionStore)
    private _connection?: ConnectionState;

    override connectedCallback(): void {
        this._buildRoutes();
        void this[glimmer].initialize();

        super.connectedCallback();

        if (!this._router.current) {
            void this._router.goto("/project");
        }
    }

    private _buildRoutes() {
        this._router.source = new LocationHashSource();

        this._router.add("/project", {
            render() {
                return html`<gl-project-overview></gl-project-overview>`;
            },
        });

        this._router.add("/boards", {
            render() {
                return html`<gl-project-boards></gl-project-boards>`;
            },
        });

        this._router.add("/parts", {
            render() {
                return html`
                    <gl-workbench-header>
                        <div slot="title">Parts</div>
                    </gl-workbench-header>
                    <gl-project-parts></gl-project-parts>
                `;
            },
        });

        this._router.add("/scripts", {
            render() {
                return html`<h3>Scripts</h3>`;
            },
        });

        this._router.add("/debug", {
            render() {
                return html`<sl-tab-group class="expand-and-scroll">
                    <sl-tab slot="nav" panel="machine">Machine</sl-tab>
                    <sl-tab slot="nav" panel="feeders">Feeders</sl-tab>
                    <sl-tab slot="nav" panel="gcode">G-code console</sl-tab>
                    <sl-tab slot="nav" panel="sysinfo">System info</sl-tab>
                    <sl-tab slot="nav" panel="rpc">RPC status</sl-tab>
                    <sl-tab-panel name="machine">
                        <gl-machine-control></gl-machine-control>
                    </sl-tab-panel>
                    <sl-tab-panel name="feeders">
                        <gl-feeder-control></gl-feeder-control>
                    </sl-tab-panel>
                    <sl-tab-panel name="gcode" class="expand">
                        <gl-gcode-console></gl-gcode-console>
                    </sl-tab-panel>
                    <sl-tab-panel name="sysinfo">
                        <gl-system-info></gl-system-info>
                    </sl-tab-panel>
                    <sl-tab-panel name="rpc">
                        <gl-debug-rpc></gl-debug-rpc>
                    </sl-tab-panel>
                </sl-tab-group>`;
            },
        });
    }

    override render() {
        const { state, error } = this._connection ?? {};

        const main = html`<div style="display: contents" slot="main">${cache(this._router.outlet())}</div>`;

        const titlebar = html`<gl-title-bar slot="title-bar">
            <div slot="title">Lighthouse</div>
        </gl-title-bar>`;

        const activitybar = html`<gl-activity-bar
            slot="activity-bar"
            selected=${this._router.current}
            @change=${this._handleActivityChange}>
            <gl-activity-bar-item value="/project" icon="widgets" title="Project"></gl-activity-bar-item>
            <gl-activity-bar-item value="/boards" icon="stacks" title="Boards"></gl-activity-bar-item>
            <gl-activity-bar-item value="/parts" icon="memory" title="Parts"></gl-activity-bar-item>
            <gl-activity-bar-item value="/scripts" icon="visibility" title="Scripts"></gl-activity-bar-item>
            <gl-activity-bar-item slot="end" value="/debug" icon="bug_report" title="Debug"></gl-activity-bar-item>
        </gl-activity-bar>`;

        const statusbar = html`<gl-status-bar slot="status-bar">
            <div slot="end">${state}</div>
        </gl-status-bar>`;

        const shell = html`<gl-shell> ${titlebar} ${activitybar} ${statusbar} ${main}</gl-shell>`;

        return html`${cache(
            state == "ready"
                ? shell
                : html`<gl-connecting-to-host .state=${state} .error=${error}></gl-connecting-to-host>`,
        )}`;
    }

    @query("gl-activity-bar")
    private _activityBar!: GlActivityBar;

    private _handleActivityChange(e: Event) {
        void this._router.goto(this._activityBar.selected);
    }
}
