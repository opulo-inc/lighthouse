/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement, type GlSidenav } from "@glimmer/elements";
import { RouteController, cache, createRef, element, html, ref, type Ref } from "@glimmer/lit";
import styles from "./workbench.styles";

import "../base/workbench-header";
import "../base/workbench-layout";
import "./cameras";
import "./machine";

@element
export class GlSettingsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _router = new RouteController(this, {
        machine: {
            render() {
                return html`<gl-settings-workbench-machine></gl-settings-workbench-machine>`;
            },
        },
        "top-camera": {
            render() {
                return html`<gl-settings-workbench-cameras which="top"></gl-settings-workbench-cameras>`;
            },
        },
        "bottom-camera": {
            render() {
                return html`<gl-settings-workbench-cameras which="bottom"></gl-settings-workbench-cameras>`;
            },
        },
    });

    override connectedCallback(): void {
        super.connectedCallback();
        void this._router.goto("machine");
    }

    private _sideNav: Ref<GlSidenav> = createRef();

    override render() {
        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <div slot="title">Settings</div>
            </gl-workbench-header>
            <gl-sidenav
                ${ref(this._sideNav)}
                slot="nav"
                selected="machine"
                @click=${this._handleNavClick}
                @change=${this._handleNavChange}>
                <gl-sidenav-item value="machine">Machine</gl-sidenav-item>
                <gl-sidenav-item value="top-camera">Top camera</gl-sidenav-item>
                <gl-sidenav-item value="bottom-camera">Bottom camera</gl-sidenav-item>]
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
