/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement, type GlActivityBar } from "@glimmer/elements";
import { LocationHashSource, RouteController, cache, css, element, html, query } from "@glimmer/lit";
import { connectionStore, initializeWithDefaultConnection, type ConnectionState } from "@glimmer/stores/connection";
import appStyles from "./app.styles";

import "@glimmer/workbenches/boards";
import "@glimmer/workbenches/debug";
import "@glimmer/workbenches/fiducials";
import "@glimmer/workbenches/parts";
import "@glimmer/workbenches/project";
import "@glimmer/workbenches/scripts";
import "@glimmer/workbenches/settings";

import { cameraioStore } from "@glimmer/stores/cameraio";
import { gcodeioStore } from "@glimmer/stores/gcodeio";
import { hostStore } from "@glimmer/stores/host";
import { motionStore } from "@glimmer/stores/motion";
import { photonioStore } from "@glimmer/stores/photonio";
import { pnpStore } from "@glimmer/stores/pnp";
import { projectStore } from "@glimmer/stores/project";
import { settingsStore } from "@glimmer/stores/settings";
import "../components/connecting-to-host";
import "../components/debug";
import "../components/shell";

@element
export class GlApp extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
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

    private _connectionState = useSelector(
        this,
        connectionStore.select(({ state, error }) => ({ state, error })),
    );

    override connectedCallback(): void {
        (async () => {
            await initializeWithDefaultConnection().connect();
            projectStore.get().initialize();
            cameraioStore.get().initialize();
            gcodeioStore.get().initialize();
            hostStore.get().initialize();
            motionStore.get().initialize();
            photonioStore.get().initialize();
            pnpStore.get().initialize();
            settingsStore.get().initialize();
        })().catch((error) => {
            console.error(error);
        });

        this._buildRoutes();

        super.connectedCallback();

        if (!this._router.current) {
            void this._router.goto("/project");
        }
    }

    private _buildRoutes() {
        this._router.source = new LocationHashSource();

        this._router.add("/project", {
            render() {
                return html`<gl-project-workbench></gl-project-workbench>`;
            },
        });

        this._router.add("/boards", {
            render() {
                return html`<gl-boards-workbench></gl-boards-workbench>`;
            },
        });

        this._router.add("/parts", {
            render() {
                return html`<gl-parts-workbench></gl-parts-workbench> `;
            },
        });

        this._router.add("/fiducials", {
            render() {
                return html`<gl-fiducials-workbench></gl-fiducials-workbench>`;
            },
        });

        this._router.add("/scripts", {
            render() {
                return html`<gl-scripts-workbench></gl-scripts-workbench>`;
            },
        });

        this._router.add("/settings", {
            render() {
                return html`<gl-settings-workbench></gl-settings-workbench>`;
            },
        });

        this._router.add("/debug", {
            render() {
                return html`<gl-debug-workbench></gl-debug-workbench>`;
            },
        });
    }

    override render() {
        const { state, error } = this._connectionState.get();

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
            <gl-activity-bar-item value="/fiducials" icon="bottom_right_click" title="Fiducials"></gl-activity-bar-item>
            <gl-activity-bar-item value="/scripts" icon="eye_tracking" title="Scripts"></gl-activity-bar-item>
            <gl-activity-bar-item slot="end" value="/settings" icon="settings" title="Settings"></gl-activity-bar-item>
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

        return html` <gl-theme>
            ${cache(
                state == "ready"
                    ? shell
                    : html`<gl-connecting-to-host .state=${state} .error=${error}></gl-connecting-to-host>`,
            )}
        </gl-theme>`;
    }

    @query("gl-activity-bar")
    private _activityBar!: GlActivityBar;

    private _handleActivityChange(e: Event) {
        void this._router.goto(this._activityBar.selected ?? "");
    }
}
