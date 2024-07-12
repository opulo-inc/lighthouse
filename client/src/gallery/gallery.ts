/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables } from "@glimmer/common/disposable";
import { ConnectionStub, type StubCallback } from "@glimmer/common/jsonrpc";
import "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import tableStyles from "@glimmer/elements/table/table.styles";
import { LocationHashSource, RouteController, css, element, html, state } from "@glimmer/lit";
import { initializeWithStubConnection } from "@glimmer/stores/connection";
import { type GalleryContext, type GalleryEntries, type GalleryEntry } from "./types";

import { enableLiveReload } from "@glimmer/common/esbuild";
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

            nav,
            main {
                padding: 1rem;
            }

            main {
                width: 100%;
                height: 100%;
                overflow-y: auto;
                background-color: var(--color-zinc-50);
            }

            *:not(:defined) {
                outline: 3px solid magenta;
            }
        `,
    ];

    private _connectionStub!: ConnectionStub;
    private _context!: GalleryContext;
    protected _router = new RouteController(this);

    @state()
    protected _currentGalleryItem?: GalleryEntry | undefined;

    override connectedCallback() {
        enableLiveReload();
        void initializeWithStubConnection().then((stub) => {
            this._connectionStub = stub;
            this._buildContext();
            this._buildRoutes();
            super.connectedCallback();
        });
    }

    private _buildContext() {
        const connection = this._connectionStub;

        this._context = {
            host: this,
            connection,
            disposables: new Disposables(),
            stub: <T>(method: string, callback: StubCallback<T>) => {
                this._context.disposables.add(connection.stub(method, callback));
            },
            notify: (...args) => {
                window.requestAnimationFrame(() => connection.notify(...args));
            },
        };
    }

    private _buildRoutes() {
        const getContext = () => this._context;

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
            <gl-theme>
                <nav>
                    <gl-sidenav selected=${this._router.current}>${elementItems}</gl-sidenav>
                </nav>
                <main>${this._router.outlet()}</main>
            </gl-theme>
        `;
    }
}
