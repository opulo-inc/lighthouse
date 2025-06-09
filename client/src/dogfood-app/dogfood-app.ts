/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/components/connecting-to-host";
import "@glimmer/components/shell";
import { GlimmerElement, type GlActivityBar } from "@glimmer/elements";
import { LocationHashSource, RouteController, cache, element, html, query } from "@glimmer/lit";
import { connectionStore, initializeWithDefaultConnection, type ConnectionState } from "@glimmer/stores/connection";

import appStyles from "./dogfood-app.styles";
import { dogfoodStore } from "./stores/dogfood";
import "./views/dogfood-job-config";

@element
export class GlDogfoodApp extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, appStyles];

    protected _router = new RouteController(this);

    private _connectionState = useSelector(
        this,
        connectionStore.select(({ state, error }) => ({ state, error })),
    );

    override connectedCallback(): void {
        (async () => {
            await initializeWithDefaultConnection().connect();
            dogfoodStore.get().initialize();
        })().catch((error) => {
            console.error(error);
        });

        this._buildRoutes();

        super.connectedCallback();

        if (!this._router.current) {
            void this._router.goto("/default");
        }
    }

    private _buildRoutes() {
        this._router.source = new LocationHashSource();

        this._router.add("/default", {
            render() {
                return html`<gl-dogfood-job-config></gl-dogfood-job-config>`;
            },
        });
    }

    override render() {
        const { state, error } = this._connectionState.get();

        const stateIcons: Record<ConnectionState["state"], string> = {
            none: "signal_wifi_bad",
            ready: "wifi",
            connecting: "signal_wifi_statusbar_not_connected",
            closed: "signal_wifi_bad",
        };

        const main = html`<div style="display: contents" slot="main">${cache(this._router.outlet())}</div>`;

        const titlebar = html`<gl-title-bar slot="title-bar" icon="pets">
            <div slot="title">Dogfood</div>
            <gl-icon>${stateIcons[state ?? "none"]}</gl-icon>
        </gl-title-bar>`;

        const activitybar = html`<gl-activity-bar
            slot="activity-bar"
            selected=${this._router.current}
            @change=${this._handleActivityChange}>
            <gl-activity-bar-item value="/default" icon="widgets" title="Default"></gl-activity-bar-item>
        </gl-activity-bar>`;

        const shell = html`<gl-shell>${titlebar} ${activitybar} ${main}</gl-shell>`;

        return html`<gl-theme>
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
