/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables } from "@glimmer/common/disposable";
import { enableLiveReload } from "@glimmer/common/esbuild";
import { ConnectionStub, type StubCallback } from "@glimmer/common/jsonrpc";
import designTokensStyles from "@glimmer/design-tokens/design-tokens.styles";
import "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import tableStyles from "@glimmer/elements/table/table.styles";
import { LocationHashSource, RouteController, css, element, html, state } from "@glimmer/lit";
import { Glimmer } from "@glimmer/stores";
import { getConnection } from "@glimmer/stores/connection";
import { setGlimmer } from "@glimmer/stores/globals";
import { type GalleryContext, type GalleryEntries, type GalleryEntry } from "./types";

import generatedEntries from "./gallery-entries.generated";

const galleryDefs: Record<string, Record<string, GalleryEntries>> = {
    "Design tokens": {},
    Elements: {},
    Components: {},
    Other: {},
};

const rawGroupMap: Record<string, string> = {
    "design-tokens": "Design tokens",
    elements: "Elements",
    components: "Components",
};

for (const entry of generatedEntries) {
    const group = rawGroupMap[entry.group] ?? "Other";
    const dest = (galleryDefs[group] ??= {});
    dest[entry.name] = entry.entries;
}

@element
export class GlGallery extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        designTokensStyles,
        tableStyles,
        css`
            :host {
                display: grid;
                grid-template-columns: max-content 1fr;
                width: 100%;
                height: 100%;
            }

            nav {
                overflow-y: scroll;
                background: rgba(25 25 25 / 100%);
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

        for (const [_, group] of Object.entries(galleryDefs)) {
            for (const [elementName, stateDefs] of Object.entries(group)) {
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
    }

    override render() {
        const elementItems = [];

        for (const [groupName, group] of Object.entries(galleryDefs)) {
            elementItems.push(html`<gl-sidenav-header>${groupName}</gl-sidenav-header>`);
            for (const [elementName, stateDefs] of Object.entries(group)) {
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
                    stateItems.push(
                        html`<gl-sidenav-item href="#${route}" value=${route}>${stateName}</gl-sidenav-item>`,
                    );
                }
                elementItems.push(html`<gl-sidenav-item>${elementName} ${stateItems}</gl-sidenav-item>`);
            }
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
    connection.stub("project.status", () => {
        return { result: {} };
    });
    return connection;
}
