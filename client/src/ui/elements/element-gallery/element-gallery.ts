/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables } from "@glimmer/base/disposable";
import { enableLiveReload } from "@glimmer/base/esbuild";
import { ConnectionStub, type StubCallback } from "@glimmer/base/jsonrpc";
import { LocationHashSource, RouteController, css, customElement, html, state } from "@glimmer/base/lit";
import { Glimmer } from "@glimmer/core";
import { getConnection } from "@glimmer/core/connection";
import { setGlimmer } from "@glimmer/core/globals";
import { GlimmerElement } from "@glimmer/ui/internals";
import designTokensStyles from "@glimmer/ui/internals/design-tokens.styles";
import tableStyles from "@glimmer/ui/internals/table.styles";
import { appStyles } from "../app";
import "../shoelace";
import { galleryDefs } from "./gallery-defs";
import { type GalleryContext, type GalleryEntry } from "./types";

@customElement("gl-element-gallery")
export class GlElementGallery extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        designTokensStyles,
        tableStyles,
        appStyles,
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
                overflow-y: scroll;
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
                overflow-y: auto;
            }

            *:not(:defined) {
                outline: 3px solid magenta;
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

        await this._initGlimmer();
        this._buildRoutes();

        super.connectedCallback();
    }

    private async _initGlimmer() {
        await this._glimmer.initialize();
        setGlimmer(this._glimmer);
    }

    private _buildRoutes() {
        const connectionStub = getConnection() as ConnectionStub;

        const getContext = () => this._galleryContext;
        this._galleryContext = {
            host: this,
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
    }

    override render() {
        const elementItems = [];

        for (const [elementName, stateDefs] of Object.entries(galleryDefs)) {
            const stateDefArray = Object.entries(stateDefs);

            if (stateDefArray.length == 1) {
                // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
                const defaultStateName = stateDefArray[0]![0];
                const route = `/${elementName}/${defaultStateName}`;
                elementItems.push(
                    html`<gl-sidenav-item href="#${route}" value=${route}>${elementName}</gl-sidenav-item>`,
                );
                continue;
            }

            const stateItems = [];
            for (const [stateName] of stateDefArray) {
                const route = `/${elementName}/${stateName}`;
                stateItems.push(html`<gl-sidenav-item href="#${route}" value=${route}>${stateName}</gl-sidenav-item>`);
            }
            elementItems.push(html`<gl-sidenav-item>${elementName} ${stateItems}</gl-sidenav-item>`);
        }

        return html`
            <nav>
                <gl-sidenav selected=${this._router.current}>${elementItems}</gl-sidenav>
            </nav>
            <main>${this._router.outlet()}</main>
        `;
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
    connection.stub("photon.status", () => {
        return {
            result: null,
        };
    });
    return connection;
}
