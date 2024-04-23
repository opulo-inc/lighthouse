/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SlSelectionChangeEvent } from "@shoelace-style/shoelace";
import { css, html, type PropertyValueMap } from "lit";
import { customElement, state } from "lit/decorators.js";
import { DeferredPromise } from "../../../base/async";
import { Disposables } from "../../../base/disposable";
import { ConnectionStub } from "../../../base/jsonrpc";
import { IGlimmer } from "../../../core/glimmer";
import { setGlimmer } from "../../../core/globals";
import { GlimmerRPC } from "../../../core/rpc/rpc";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import themeStyles from "../app/theme.styles";
import { galleryDefs, type GalleryContext, type GalleryEntry } from "./gallery-defs";

class GlimmerStub extends IGlimmer {
    override rpc = new GlimmerRPC(new ConnectionStub());

    public override async initialize(): Promise<void> {
        await this.rpc.connection.connect();
        this.setState({
            connection: {
                state: this.rpc.connection.state,
                url: "http://example.com",
            },
        });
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
    private _galleryContext!: GalleryContext;

    private _glimmer = new GlimmerStub();

    override async connectedCallback() {
        await this._glimmer.initialize();
        setGlimmer(this._glimmer);

        this._galleryContext = {
            glimmer: this._glimmer,
            connection: this._glimmer.rpc.connection as ConnectionStub,
            disposables: new Disposables(),
            renderComplete: new DeferredPromise(),
        };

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

    protected override updated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        super.updated(_changedProperties);
        if (!this._galleryContext.renderComplete.settled) {
            // Use requestAnimationFrame to wait for all child elements to render.
            window.requestAnimationFrame(() => {
                this._galleryContext.renderComplete.resolve();
                void this._currentGalleryItem?.afterRender?.(this._galleryContext);
            });
        }
    }

    _renderCurrentView() {
        if (this._currentGalleryItem) {
            return this._currentGalleryItem.render();
        } else {
            return html`No item selected`;
        }
    }

    async _handleSelect({ detail: { selection } }: SlSelectionChangeEvent) {
        const element = selection[0]?.dataset["element"];
        const state = selection[0]?.dataset["state"];
        if (!element || !state) {
            return;
        }

        await this._currentGalleryItem?.teardown?.(this._galleryContext);
        this._galleryContext.disposables.dispose();
        this._galleryContext.disposables = new Disposables();
        this._galleryContext.renderComplete = new DeferredPromise();

        this._currentGalleryItem = galleryDefs[element]?.[state];

        if (this._currentGalleryItem) {
            await this._currentGalleryItem.setup?.(this._galleryContext);
        }
    }
}
