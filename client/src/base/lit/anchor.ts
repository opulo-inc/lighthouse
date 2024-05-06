/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * AnchorLike provides behavior for custom elements to act like <a> tags.
 *
 * When a LitElement is mixed in with IsAnchorLike, it gains common anchor
 * attributes and properties like href, rel, target, etc., and gain the common
 * behavior for click() and the `click` event. Basically, the element will
 * act like a normal <a> tag.
 */

import { LitElement, property, type MixinBase, type MixinReturn, type ReactiveController } from "@glimmer/base/lit";

export class AnchorProxyController implements ReactiveController {
    private _anchor: HTMLAnchorElement | null = null;

    constructor(private readonly _host: LitElement & IAnchorLike) {
        _host.addController(this);
    }
    hostConnected(): void {
        this._host.addEventListener("click", this._handleHostClick);
    }
    hostDisconnected(): void {
        this._host.removeEventListener("click", this._handleHostClick);
    }
    hostUpdated(): void {
        if (this._host.href && !this._host.role) {
            this._host.role = "link";
        }
    }

    public get disabled() {
        const host = this._host;
        return host.disabled || host.hasAttribute("disabled") || host.ariaDisabled;
    }

    public get anchor() {
        if (!this._host.href) {
            return null;
        }
        if (!this._anchor) {
            this._anchor = document.createElement("a");
        }
        // Always update attributes just in case ours have changed.
        this._anchor.href = this._host.href;
        this._anchor.rel = this._host.rel ?? "";
        this._anchor.target = this._host.target ?? "";
        this._anchor.referrerPolicy = this._host.referrerPolicy ?? "";
        if (this._host.download !== undefined) {
            this._anchor.download = this._host.download;
        }
        return this._anchor;
    }

    private _handleHostClick = (e: MouseEvent) => {
        if (this.disabled) {
            e.stopImmediatePropagation();
            e.preventDefault();
            return;
        }
        this.anchor?.click();
    };
}

export type ReferrerPolicy =
    | "no-referrer"
    | "no-referrer-when-downgrade"
    | "origin"
    | "origin-when-cross-origin"
    | "same-origin"
    | "strict-origin"
    | "strict-origin-when-cross-origin"
    | "unsafe-url"
    | "";

export type IAnchorLike = {
    anchor: HTMLAnchorElement | null;
    href?: string | undefined;
    rel?: string | undefined;
    target?: string | undefined;
    download?: string | undefined;
    referrerPolicy?: ReferrerPolicy | undefined;
    disabled?: boolean;
};

export const IsAnchorLike = <T extends MixinBase>(superClass: T) => {
    class IsAnchorLike extends superClass implements IAnchorLike {
        private anchorProxy: AnchorProxyController = new AnchorProxyController(this);

        public get anchor(): HTMLAnchorElement | null {
            return this.anchorProxy.anchor;
        }

        @property({ type: Boolean, reflect: true })
        disabled: boolean = false;

        @property({ type: String, reflect: true })
        href: string = "";

        @property({ type: String, reflect: true })
        rel: string = "";

        @property({ type: String, reflect: true })
        target: string = "";

        @property({ attribute: "referrerpolicy", type: String, reflect: true })
        referrerPolicy: ReferrerPolicy = "";

        @property({ type: String, reflect: true })
        download: string | undefined = undefined;
    }

    return IsAnchorLike as MixinReturn<T, IAnchorLike>;
};
