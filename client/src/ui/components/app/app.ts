/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/activity-bar";
import "@glimmer/elements/status-bar";
import "@glimmer/elements/title-bar";
import "@glimmer/elements/workbench";
import { LocationHashSource, RouteController, cache, css, element, html, query, useStore } from "@glimmer/lit";
import { connectionStore, getGlimmer, type ConnectionState } from "@glimmer/stores";
import designTokensStyles from "@glimmer/ui/design-tokens/design-tokens.styles";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../connecting-to-host";
import "../debug";
import "../debug-workbench";
import "../parts-workbench";
import "../project";
import "../shell";

import type { GlActivityBar } from "@glimmer/elements/activity-bar";
import appStyles from "./app.styles";

@element
export class GlApp extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        designTokensStyles,
        appStyles,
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
        void getGlimmer().initialize();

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
                return html`<gl-parts-workbench></gl-parts-workbench> `;
            },
        });

        this._router.add("/scripts", {
            render() {
                return html`<h3>Scripts</h3>`;
            },
        });

        this._router.add("/debug", {
            render() {
                return html`<gl-debug-workbench></gl-debug-workbench>`;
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

        const stateIcons: Record<ConnectionState["state"], string> = {
            none: "error",
            ready: "check_circle",
            connecting: "circle",
            closed: "error",
        };

        const statusbar = html`<gl-status-bar slot="status-bar">
            <div slot="end"><gl-icon>${stateIcons[state ?? "none"]}</gl-icon></div>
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
        void this._router.goto(this._activityBar.selected ?? "");
    }
}
