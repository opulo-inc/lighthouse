/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * AnchorLike and AnchorProxyController provide behaviors for custom elements
 * to act like <a> tags.
 */

import {
    LitElement,
    createRef,
    html,
    ifDefined,
    property,
    ref,
    type ReactiveController,
    type Ref,
    type TemplateResult,
    type nothing,
} from "./aliases";
import { type MixinBase, type MixinReturn } from "./mixin";

export type IAnchorLike = {
    renderAnchor(options?: RenderAnchorOptions): TemplateResult;
    anchor: HTMLAnchorElement | null;
    disabled: boolean;
    label?: string;
    href?: string;
    rel?: string;
    target?: string;
    download?: string;
    referrerPolicy?: ReferrerPolicy;
};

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

export type RenderAnchorOptions = {
    id?: string;
    fallbackHref?: string;
    className?: string;
    hidden?: boolean;
    anchorContent?: TemplateResult | TemplateResult[] | typeof nothing;
    labelledby?: string;
    tabindex?: -1 | 0;
    click?(event: MouseEvent): void;
};

/**
 * Provides common attributes for link-like elements
 *
 * When a LitElement is mixed in with IsAnchorLike, it gains common anchor
 * attributes and properties like href, rel, target, etc. Additionally, it'll
 * have a `renderAnchor()` method for rendering an `<a>` into the shadow DOM.
 */
export const IsAnchorLike = <T extends MixinBase>(superClass: T) => {
    class IsAnchorLike extends superClass implements IAnchorLike {
        private _anchorRef: Ref<HTMLAnchorElement> = createRef();

        get anchor(): HTMLAnchorElement | null {
            return this._anchorRef.value ?? null;
        }

        renderAnchor({
            id,
            fallbackHref,
            className,
            labelledby,
            hidden,
            tabindex,
            anchorContent,
            click,
        }: RenderAnchorOptions = {}) {
            anchorContent ??= html`<slot></slot>`;

            return html`<a
                ${ref(this._anchorRef)}
                id=${ifDefined(id)}
                class=${ifDefined(className)}
                href=${ifDefined(this.href ?? fallbackHref)}
                download=${ifDefined(this.download)}
                target=${ifDefined(this.target)}
                aria-label=${ifDefined(this.label)}
                aria-labelledby=${ifDefined(labelledby)}
                aria-hidden=${ifDefined(hidden ? "true" : undefined)}
                tabindex=${ifDefined(tabindex)}
                referrerpolicy=${ifDefined(this.referrerPolicy)}
                rel=${ifDefined(this.rel)}
                @click=${(e: MouseEvent) => this._handleAnchorClick(e, click)}
                >${anchorContent}</a
            >`;
        }

        @property({ type: Boolean, reflect: true })
        disabled: boolean = false;

        @property({ type: String, reflect: true })
        label?: string;

        @property({ type: String, reflect: true })
        href?: string;

        @property({ type: String, reflect: true })
        rel?: string;

        @property({ type: String, reflect: true })
        target?: string;

        @property({ attribute: "referrerpolicy", type: String, reflect: true })
        referrerPolicy?: ReferrerPolicy;

        @property({ type: String, reflect: true })
        download?: string;

        private _handleAnchorClick(e: MouseEvent, callback?: (e: MouseEvent) => void) {
            if (this.disabled) {
                e.stopImmediatePropagation();
                e.preventDefault();
                return;
            }
            if (callback) {
                callback(e);
            }
        }
    }

    return IsAnchorLike as MixinReturn<T, IAnchorLike>;
};

type AnchorProxyControllerOptions = {
    preventDefault: false;
    stopPropagation: false;
};

/**
 * Proxies clicks on an anchor-like host element to its anchor, enforcing
 * anchor-like behavior for the entire element.
 *
 * You *must* render the link into the shadow DOM using `renderAnchor()`. The
 * anchor can be hidden by passing in `hidden` as an option to `renderAnchor()`.
 */
export class AnchorProxyController implements ReactiveController {
    private _options: AnchorProxyControllerOptions = {
        preventDefault: false,
        stopPropagation: false,
    };

    constructor(
        private readonly _host: LitElement & IAnchorLike,
        options?: AnchorProxyControllerOptions,
    ) {
        Object.assign(this._options, options);
        _host.addController(this);
    }

    hostConnected(): void {
        this._host.addEventListener("click", this._handleHostClick);
    }
    hostDisconnected(): void {
        this._host.removeEventListener("click", this._handleHostClick);
    }
    hostUpdated(): void {
        if (!this._host.role) {
            this._host.role = "link";
        }
    }

    private _handleHostClick = (e: MouseEvent) => {
        this._host.anchor?.click();
    };
}
