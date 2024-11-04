/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables } from "@glimmer/common/disposable";
import { enableLiveReload } from "@glimmer/common/esbuild";
import { ConnectionStub, type StubCallback } from "@glimmer/common/jsonrpc";
import "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import tableStyles from "@glimmer/elements/table/table.styles";
import { LocationHashSource, RouteController, createRef, element, html, ref } from "@glimmer/lit";
import { initializeWithStubConnection } from "@glimmer/stores/connection";
import { type GalleryContext, type GalleryEntries } from "./types";

import { designTokensStyles } from "@glimmer/design-tokens";
import type { GlSidenav } from "@glimmer/elements";
import generatedEntries from "./gallery-entries.generated";
import galleryStyles from "./gallery.styles";

const galleryDefs: Record<string, Record<string, GalleryEntries>> = {
    "Design tokens": {},
    Elements: {},
    Components: {},
    Workbench: {},
    Other: {},
};

const rawGroupMap: Record<string, string> = {
    "design-tokens": "Design tokens",
    elements: "Elements",
    components: "Components",
    workbenches: "Workbench",
};

for (const entry of generatedEntries) {
    const group = rawGroupMap[entry.group] ?? "Other";
    const dest = (galleryDefs[group] ??= {});
    dest[entry.name] = entry.entries;
}

@element
export class GlGallery extends GlimmerElement {
    static override styles = [designTokensStyles, ...GlimmerElement.styles, tableStyles, galleryStyles];

    private _connectionStub!: ConnectionStub;
    private _context!: GalleryContext;
    private _router = new RouteController(this);
    private _nav = createRef<GlSidenav>();

    override connectedCallback() {
        enableLiveReload();
        const stub = initializeWithStubConnection();
        void stub.connect();
        this._connectionStub = stub;
        this._buildContext();
        this._buildRoutes();
        super.connectedCallback();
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
                    elementItems.push(html`<gl-sidenav-item value=${route}>${elementName}</gl-sidenav-item>`);
                    continue;
                }

                const stateItems = [];
                for (const [stateName] of stateDefArray) {
                    const route = `/${elementName}/${stateName}`;
                    stateItems.push(html`<gl-sidenav-item value=${route}>${stateName}</gl-sidenav-item>`);
                }
                elementItems.push(html`<gl-sidenav-item>${elementName} ${stateItems}</gl-sidenav-item>`);
            }
        }

        return html`
            <gl-theme>
                <nav>
                    <gl-sidenav ${ref(this._nav)} selected=${this._router.current} @change=${this._handleNavChange}>
                        ${elementItems}
                    </gl-sidenav>
                </nav>
                <main>${this._router.outlet()}</main>
            </gl-theme>
        `;
    }

    private async _handleNavChange(e: Event) {
        const dest = this._nav.value?.selected;
        if (!dest) {
            return;
        }
        await this._router.goto(dest);
    }
}
