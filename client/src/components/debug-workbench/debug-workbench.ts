/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/shoelace";
import type { GlSidenav } from "@glimmer/elements/sidenav";
import { RouteController, cache, createRef, element, html, ref, type Ref } from "@glimmer/lit";
import "../debug/debug-rpc";
import "../feeder-control";
import "../gcode-console";
import "../machine-control";
import "../system-info";
import styles from "./debug-workbench.styles";

@element
export class GlDebugWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _router = new RouteController(this, {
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
        void this._router.goto("machine");
    }

    private _sideNav: Ref<GlSidenav> = createRef();

    override render() {
        return html`<gl-workbench-header>
                <div slot="title">Debug</div>
            </gl-workbench-header>
            <div class="container">
                <div class="nav">
                    <gl-sidenav
                        ${ref(this._sideNav)}
                        selected="machine"
                        @click=${this._handleNavClick}
                        @change=${this._handleNavChange}>
                        <gl-sidenav-item value="machine">Machine</gl-sidenav-item>
                        <gl-sidenav-item value="feeders">Feeders</gl-sidenav-item>
                        <gl-sidenav-item value="gcode">G-code console</gl-sidenav-item>
                        <gl-sidenav-item value="system">System info</gl-sidenav-item>
                        <gl-sidenav-item value="rpc">RPCs</gl-sidenav-item>
                    </gl-sidenav>
                </div>
                <div class="outlet">${cache(this._router.outlet())}</div>
            </div>`;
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
