/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SlSelectionChangeEvent } from "@shoelace-style/shoelace";
import { css, html } from "lit";
import { customElement, state } from "lit/decorators.js";
import { Disposables } from "../../../base/disposable";
import { enableLiveReload } from "../../../base/esbuild";
import { ConnectionStub } from "../../../base/jsonrpc";
import type { StubCallback } from "../../../base/jsonrpc/connection-stub";
import { LocationHashSource, RouteController } from "../../../base/lit/route";
import { Glimmer } from "../../../core/glimmer";
import { setGlimmer } from "../../../core/globals";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import themeStyles from "../app/theme.styles";
import { galleryDefs } from "./gallery-defs";
import { type GalleryContext, type GalleryEntry } from "./types";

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

    protected _router = new RouteController(this);

    @state()
    protected _currentGalleryItem?: GalleryEntry | undefined;
    private _galleryContext!: GalleryContext;

    private _glimmer = new Glimmer({ makeConnection: makeStubConnection });

    override async connectedCallback() {
        enableLiveReload();

        await this._glimmer.initialize();
        setGlimmer(this._glimmer);
        const initialGlimmerState = { ...this._glimmer.state };
        const connectionStub = this._glimmer.rpc.connection as ConnectionStub;

        const getContext = () => this._galleryContext;
        this._galleryContext = {
            glimmer: this._glimmer,
            connection: connectionStub,
            disposables: new Disposables(),
            stub: <T>(method: string, callback: StubCallback<T>) => {
                const ctx = getContext();
                ctx.disposables.add(ctx.connection.stub(method, callback));
            },
            notify: (...args) => {
                window.requestAnimationFrame(() => connectionStub.notify(...args));
            },
        };

        this._router.source = new LocationHashSource();
        this._router.fallback = {
            render() {
                return html`No item selected`;
            },
        };

        for (const [elementName, stateDefs] of Object.entries(galleryDefs)) {
            for (const [stateName, def] of Object.entries(stateDefs)) {
                this._router.add(`/${elementName}/${stateName}`, {
                    async enter() {
                        const ctx = getContext();
                        ctx.disposables.dispose();
                        ctx.disposables = new Disposables();
                        ctx.glimmer.state = { ...initialGlimmerState };
                        await def.setup?.(getContext());
                    },
                    render() {
                        return def.render(getContext());
                    },
                    async rendered() {
                        await def.afterRender?.(getContext());
                    },
                });
            }
        }

        super.connectedCallback();
    }

    override render() {
        const elementItems = [];

        for (const [elementName, stateDefs] of Object.entries(galleryDefs)) {
            const stateDefArray = Object.entries(stateDefs);

            if (stateDefArray.length == 1) {
                // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
                const defaultStateName = stateDefArray[0]![0];
                const route = `/${elementName}/${defaultStateName}`;
                elementItems.push(html`<sl-tree-item data-route=${route}>${elementName}</sl-tree-item>`);
                continue;
            }

            const stateItems = [];
            for (const [stateName] of stateDefArray) {
                const route = `/${elementName}/${stateName}`;
                stateItems.push(html`<sl-tree-item data-route=${route}>${stateName}</sl-tree-item>`);
            }
            elementItems.push(html`<sl-tree-item expanded>${elementName} ${stateItems}</sl-tree-item>`);
        }
        return html`
            <nav>
                <sl-tree selection="leaf" @sl-selection-change=${this._handleSelect}>${elementItems}</sl-tree>
            </nav>
            <main>${this._router.outlet()}</main>
        `;
    }

    async _handleSelect({ detail: { selection } }: SlSelectionChangeEvent) {
        await this._router.goto(selection[0]?.dataset["route"] ?? "");
    }
}

function makeStubConnection() {
    const connection = new ConnectionStub();
    /* Glimmer calls these two RPCs during initialize(), so they need to be stubbed with something */
    connection.stub("host.system_info", () => {
        return {
            result: {
                hostname: "example",
                platform: "linux",
                python_version: "3.12",
                os_name: "linux",
                os_version: "1",
                kernel_name: "linux",
                kernel_version: "1",
                cpu_name: "example",
                cpu_cores: 1,
                cpu_freq: 1,
                cpu_arch: "example",
                memory: 1,
                python_info: {},
            },
        };
    });
    connection.stub("machine.status", () => {
        return {
            result: {
                connected: false,
            },
        };
    });
    return connection;
}
