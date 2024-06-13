/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { asMap } from "@glimmer/common/map";
import { stripStart } from "@glimmer/common/string";
import type { ReactiveController, ReactiveControllerHost, TemplateResult } from "./aliases";

export type RouteParams = Record<string, string>;
export type Route = {
    enter?: (params: Readonly<RouteParams>) => Promise<void> | void;
    render?: (params: Readonly<RouteParams>) => TemplateResult;
    rendered?: (params: Readonly<RouteParams>) => Promise<void> | void;
};
export type RouteMap = Map<string, Route>;
export type RouteMapLike = RouteMap | Record<string, Route>;
const EmptyParams = {};

/**
 * Basic reactive controller for routing.
 *
 * Routing can mean a lot of things, but in this case, the goal is to pick from a set of `render()`
 * methods (the *routes*), call it, and display its contents (that's the *outlet*). This controller
 * handles setting, swapping, and rendering the routes.
 *
 * Note that by design doesn't handle wiring the * routing up to external state (like the URL, hash,
 * or localStorage). That's done separately by the optionally provided `RouteSource`.
 *
 * Loosely based on Lit's @lit-labs/router, but greatly simplified.
 * - https://github.com/lit/lit/blob/aa4fc3eff349b202861e597ef7554934b9eaa19a/packages/labs/router/src/router.ts
 */
export class RouteController implements ReactiveController {
    public routes: RouteMap = new Map();
    public fallback?: Route;
    public source?: RouteSource;

    private _routeListener?: IDisposable;
    private _currentRouteName: string = "";
    private _currentRoute: Route | undefined;
    private _currentRouteParams: RouteParams = EmptyParams;

    public get current() {
        return this._currentRouteName;
    }
    public get currentParams() {
        return this._currentRouteParams;
    }

    constructor(
        private readonly _host: ReactiveControllerHost,
        routes?: RouteMapLike,
        routeSource?: RouteSource,
    ) {
        _host.addController(this);
        this.routes = routes ? asMap(routes) : this.routes;

        if (routeSource !== undefined) {
            this.source = routeSource;
        }
    }

    hostConnected() {
        if (this.source) {
            this._routeListener = this.source.listen((name, params) => {
                return this.goto(name, params);
            });
            if (!this._currentRoute) {
                void this.goto(...this.source.get());
            }
        } else {
            if (!this._currentRoute) {
                void this.goto("");
            }
        }
    }

    hostDisconnected() {
        this._routeListener?.dispose();
    }

    public add(name: string, route: Route) {
        this.routes.set(name, route);
    }

    public async goto(name: string, params?: RouteParams) {
        let dest = name ? this.routes.get(name) : undefined;
        dest ??= this.fallback;
        params ??= EmptyParams;

        if (!Object.is(this._currentRoute, dest) || !Object.is(this._currentRouteParams, params)) {
            this._currentRoute = dest;
            this._currentRouteName = name;
            this._currentRouteParams = params;
            this.source?.push(name ?? "", params);

            await this._currentRoute?.enter?.(params);

            this._host.requestUpdate();

            await this._host.updateComplete;
            // Use requestAnimationFrame to wait for all child elements to render.
            window.requestAnimationFrame(() => {
                void this._currentRoute?.rendered?.(params);
            });
        }
    }

    public outlet() {
        return this._currentRoute?.render?.(this._currentRouteParams);
    }
}

type RouteChangeCallback = (name: string, params: RouteParams) => void | Promise<void>;

/**
 * A route source connects an external state such as the URL, hash, localStorage, or some remote data source
 * to a Router, allowing the Router to save and restore its current route and parameters..
 */
export interface RouteSource {
    listen(callback: RouteChangeCallback): IDisposable;
    push(name: string, params: RouteParams): void;
    get(): [string, RouteParams];
}

/**
 * A basic route source that uses the URL's hash to store the current route and parameters.
 */
export class LocationHashSource implements RouteSource {
    listen(callback: RouteChangeCallback): IDisposable {
        const handleHashChange = (e: HashChangeEvent) => {
            void callback(...this.get());
        };

        window.addEventListener("hashchange", handleHashChange);

        return {
            dispose() {
                window.removeEventListener("hashchange", handleHashChange);
            },
        };
    }

    push(name: string, params: RouteParams): void {
        const dest = this.encodeHash(name, params);
        if (window.location.hash != dest) {
            window.history.pushState({}, "", dest);
        }
    }

    get(): [string, RouteParams] {
        return this.decodeHash(window.location.hash);
    }

    private encodeHash(name: string, params: RouteParams) {
        let encodedParams = "";
        if (!Object.is(params, EmptyParams) && Object.entries(params).length) {
            encodedParams = "?" + new URLSearchParams(params).toString();
        }

        // Avoid setting an empty #
        if (!name && !encodedParams) {
            return "";
        }

        return `#${name}${encodedParams}`;
    }

    private decodeHash(hash: string): [string, RouteParams] {
        hash = decodeURIComponent(stripStart(hash, "#"));

        if (!hash) {
            return ["", EmptyParams];
        }

        if (!hash.includes("?")) {
            return [hash, EmptyParams];
        }

        const [name, encodedParams] = hash.split("?", 2) as [string, string];
        const params = Object.fromEntries(new URLSearchParams(encodedParams).entries());

        return [name, params];
    }
}
