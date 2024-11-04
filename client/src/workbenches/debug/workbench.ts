/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement, type GlSidenav } from "@glimmer/elements";
import { RouteController, cache, createRef, element, html, ref, type Ref } from "@glimmer/lit";
import styles from "./workbench.styles";

import "@glimmer/components/debug/debug-rpc";
import "@glimmer/components/feeder-control";
import "@glimmer/components/gcode-console";
import "@glimmer/components/machine-control";
import "@glimmer/components/system-info";
import "../base/workbench-header";
import "../base/workbench-layout";
import "./pnp-debug";

@element
export class GlDebugWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _router = new RouteController(this, {
        pnp: {
            render() {
                return html`<gl-pnp-debug></gl-pnp-debug>`;
            },
        },
        machine: {
            render() {
                return html`<gl-machine-control></gl-machine-control>`;
            },
        },
        feeders: {
            render() {
                return html`<gl-feeder-control></gl-feeder-control>`;
            },
        },
        gcode: {
            render() {
                return html`<gl-gcode-console></gl-gcode-console>`;
            },
        },
        system: {
            render() {
                return html`<gl-system-info></gl-system-info>`;
            },
        },
        rpc: {
            render() {
                return html`<gl-debug-rpc></gl-debug-rpc>`;
            },
        },
    });

    override connectedCallback(): void {
        super.connectedCallback();
        void this._router.goto("pnp");
    }

    private _sideNav: Ref<GlSidenav> = createRef();

    override render() {
        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <div slot="title">Debug</div>
            </gl-workbench-header>
            <gl-sidenav
                ${ref(this._sideNav)}
                slot="nav"
                selected="pnp"
                @click=${this._handleNavClick}
                @change=${this._handleNavChange}>
                <gl-sidenav-item value="pnp">PNP</gl-sidenav-item>
                <gl-sidenav-item value="machine">Machine</gl-sidenav-item>
                <gl-sidenav-item value="feeders">Feeders</gl-sidenav-item>
                <gl-sidenav-item value="gcode">G-code console</gl-sidenav-item>
                <gl-sidenav-item value="system">System info</gl-sidenav-item>
                <gl-sidenav-item value="rpc">RPCs</gl-sidenav-item>
            </gl-sidenav>
            <main>${cache(this._router.outlet())}</main>
        </gl-workbench-layout>`;
    }

    private _handleNavClick(e: Event) {
        e.preventDefault();
    }

    private _handleNavChange() {
        const selected = this._sideNav.value?.selected;
        if (selected) {
            void this._router.goto(selected);
        }
    }
}
