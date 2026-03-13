/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables } from "@glimmer/common/disposable";
import { enableLiveReload } from "@glimmer/common/esbuild";
import { StubTransport, type StubCallback } from "@glimmer/common/jsonrpc";
import "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import tableStyles from "@glimmer/elements/table/table.styles";
import { LocationHashSource, RouteController, createRef, element, html, ref } from "@glimmer/lit";
import { createStub } from "@glimmer/rpc";

import { mapValues } from "@glimmer/common/object";
import { stripEnd, stripStart } from "@glimmer/common/string";

import { designTokensStyles } from "@glimmer/design-tokens";
import type { GlSidenav } from "@glimmer/elements";

import galleryStyles from "./gallery.styles";
import { type GalleryContext, type GalleryEntries } from "./types";

import GalleryModules from "glob:../**/*.gallery.ts";

interface GalleryModule {
    path: string;
    pathParts: string[];
    group: string;
    humanName: string;
    fullHumanName: string;
    entries: GalleryEntries;
}

const galleries: Record<string, GalleryModule> = mapValues(GalleryModules, (mod, path) => {
    const cleanedPath = stripEnd(stripStart(path, "./src/"), ".gallery.ts");
    let parts = cleanedPath.split("/");

    // Remove redundant endings, e.g. "button" from "button/button"
    while (parts.length > 1 && parts[parts.length - 1] === parts[parts.length - 2]) {
        parts = parts.slice(0, -1);
    }

    // Assign a group based on the first path part.
    const group = parts[0] ?? "ungrouped";

    const fullHumanName = parts.join("/");
    const humanName = parts.slice(1).join("/");

    return {
        path,
        pathParts: parts,
        group,
        humanName,
        fullHumanName,
        entries: mod.default as GalleryEntries,
    };
});

@element
export class GlGallery extends GlimmerElement {
    static override styles = [designTokensStyles, ...GlimmerElement.styles, tableStyles, galleryStyles];

    private _transportStub!: StubTransport;
    private _context!: GalleryContext;
    private _router = new RouteController(this);
    private _nav = createRef<GlSidenav>();

    override connectedCallback() {
        enableLiveReload();
        const { transport } = createStub();
        this._transportStub = transport;
        this._buildContext();
        this._buildRoutes();
        super.connectedCallback();
    }

    private _buildContext() {
        const transport = this._transportStub;

        this._context = {
            host: this,
            transport: transport,
            disposables: new Disposables(),
            stub: <T>(method: string, callback: StubCallback<T>) => {
                this._context.disposables.add(transport.stub(method, callback));
            },
            notify: (...args) => {
                window.requestAnimationFrame(() => transport.notify(...args));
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

        for (const [_, mod] of Object.entries(galleries)) {
            for (const [entryName, entry] of Object.entries(mod.entries)) {
                const routePath = `/${mod.path}/${entryName}`;
                this._router.add(routePath, {
                    async enter() {
                        const ctx = getContext();
                        ctx.disposables.dispose();
                        ctx.disposables = new Disposables();
                        await entry.setup?.(getContext());
                    },
                    render() {
                        return entry.render(getContext());
                    },
                    async rendered() {
                        await entry.afterRender?.(getContext());
                    },
                });
            }
        }
    }

    override render() {
        const elementItems = [];

        let lastGroup = null;

        for (const [_, mod] of Object.entries(galleries)) {
            const entries = Object.entries(mod.entries);

            if (mod.group !== lastGroup) {
                lastGroup = mod.group;
                elementItems.push(html`<gl-sidenav-header>${lastGroup}</gl-sidenav-header>`);
            }

            if (entries.length == 1) {
                // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
                const defaultEntryName = entries[0]![0];
                const routePath = `/${mod.path}/${defaultEntryName}`;
                elementItems.push(html`<gl-sidenav-item value=${routePath}>${mod.humanName}</gl-sidenav-item>`);
                continue;
            }

            const stateItems = [];
            for (const [entryName] of entries) {
                const route = `/${mod.path}/${entryName}`;
                const stateDisplayName = stripEnd(entryName, ".json");
                stateItems.push(html`<gl-sidenav-item value=${route}>${stateDisplayName}</gl-sidenav-item>`);
            }
            elementItems.push(html`<gl-sidenav-item>${mod.humanName} ${stateItems}</gl-sidenav-item>`);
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
