/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SlSelectionChangeEvent } from "@shoelace-style/shoelace";
import { css, html } from "lit";
import { customElement, state } from "lit/decorators.js";
import { Disposables } from "../../../base/disposable";
import { ConnectionStub } from "../../../base/jsonrpc";
import { IGlimmer } from "../../../core/glimmer";
import { setGlimmer } from "../../../core/globals";
import { GlimmerRPC } from "../../../core/rpc/rpc";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import themeStyles from "../app/theme.styles";
import { galleryDefs, type GalleryEntry } from "./gallery-defs";

class GlimmerStub extends IGlimmer {
    override rpc = new GlimmerRPC(new ConnectionStub());

    public override async initialize(): Promise<void> {
        await this.rpc.connection.connect();
    }
    public get connected(): boolean {
        return this.rpc.connection.connected;
    }
    connectToPort(port: string): Promise<void> {
        throw new Error("Method not implemented.");
    }
}

@customElement("gl-element-gallery")
export class GlElementGallery extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        themeStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;

                display: grid;
                grid-template-columns: max-content 1fr;
            }

            nav {
                background: rgba(25, 25, 25, 1);
            }

            sl-tree-item::part(label) {
                padding-right: 1rem;
            }

            nav,
            main {
                padding: 1rem;
            }

            main {
                width: 100%;
                height: 100%;
                overflow: hidden;
            }
        `,
    ];

    @state()
    protected _currentGalleryItem?: GalleryEntry | undefined;

    private _glimmer = new GlimmerStub();

    override async connectedCallback() {
        await this._glimmer.initialize();
        setGlimmer(this._glimmer);
        super.connectedCallback();
    }

    override render() {
        const elementItems = [];

        for (const [elementName, stateDefs] of Object.entries(galleryDefs)) {
            const stateItems = [];
            for (const [stateName] of Object.entries(stateDefs)) {
                stateItems.push(
                    html`<sl-tree-item data-element=${elementName} data-state=${stateName}>${stateName}</sl-tree-item>`,
                );
            }
            elementItems.push(html`<sl-tree-item expanded>${elementName} ${stateItems}</sl-tree-item>`);
        }
        return html`
            <nav>
                <sl-tree selection="leaf" @sl-selection-change=${this._handleSelect}>${elementItems}</sl-tree>
            </nav>
            <main>${this._renderCurrentView()}</main>
        `;
    }

    _renderCurrentView() {
        if (this._currentGalleryItem) {
            return this._currentGalleryItem.render();
        } else {
            return html`No item selected`;
        }
    }

    _handleSelect({ detail: { selection } }: SlSelectionChangeEvent) {
        const element = selection[0]?.dataset["element"];
        const state = selection[0]?.dataset["state"];
        if (!element || !state) {
            return;
        }

        this._currentGalleryItem?.teardown?.(this._glimmer);
        this._currentGalleryItem?.disposables?.dispose();
        this._currentGalleryItem = galleryDefs[element]?.[state];
        if (this._currentGalleryItem) {
            this._currentGalleryItem.disposables = new Disposables();
            this._currentGalleryItem.setup?.(this._glimmer);
        }
    }
}
