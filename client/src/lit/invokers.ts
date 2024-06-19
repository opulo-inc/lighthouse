/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { property } from "lit/decorators.js";
import type { MixinBase, MixinReturn } from "./mixin";

/**
 * Attributes and API for invoking actions on other elements.
 *
 * Typically, a button acts an an Invoker, which can trigger actions on other elements. Those elements can listen for
 * the `--invoke` event or use the `IsInvocable` mixin with `invokeCallback`.
 *
 * @example
 * ```html
 * <gl-button invoke-target="my-dialog" invoke-action="open">Open dialog</gl-button>
 * <gl-dialog id="my-dialog"></gl-dialog>
 * ```
 *
 *
 * Ref:
 * - https://open-ui.org/components/invokers.explainer/
 */

export interface IInvokerElement {
    /** The ID of the element to invoke */
    invokeTarget: string | null;

    /** The element to invoke, as an alternative to using invokeTarget */
    invokeTargetElement: HTMLElement | null;

    /** The optional action to pass along to the target */
    invokeAction: string | null;

    /** Dispatches an InvokeEvent on the target */
    invoke(): boolean;
}

export interface InvokeEventInit extends EventInit {
    action: string;
    invoker: HTMLElement;
}

export class InvokeEvent extends Event {
    static readonly type = "--invoke";

    readonly invoker: HTMLElement;
    readonly action: string;

    constructor(init: InvokeEventInit) {
        init = { bubbles: true, composed: true, cancelable: true, ...init };
        super(InvokeEvent.type, init);
        this.invoker = init.invoker;
        this.action = init.action;
    }
}

declare global {
    interface GlobalEventHandlersEventMap {
        "--invoke": InvokeEvent;
    }
}

/**
 * Attempts to find a target element by ID, working its way upwards from the source element through shadow DOM
 * boundaries.
 *
 * This is used by IsInvoker to provide resolution for invokeTarget, but can be used in other circumstances where
 * a target element needs to be plucked from somewhere in the shadow DOM. See also `getRootElement` and `iterateRoots`.
 *
 * Refs:
 * - https://github.com/leobalter/cross-root-aria-delegation/blob/main/explainer.md#generic-proposal
 * - https://github.com/leobalter/cross-root-aria-delegation/issues/13
 * - https://github.com/Westbrook/cross-root-aria-reflection/blob/main/cross-root-aria-reflection.md#other-patterns
 */
export function findTarget(source: HTMLElement, idref: string | null | undefined) {
    if (!idref) {
        return null;
    }

    for (const root of iterateRoots(source)) {
        const target = root.getElementById(idref);
        if (target) {
            return target;
        }
    }
    return null;
}

export function getRootElement(el: HTMLElement | ShadowRoot | Document): ShadowRoot | Document | null {
    if (el instanceof Document) {
        return null;
    } else if (el instanceof ShadowRoot) {
        return el.host.getRootNode() as ShadowRoot | Document;
    } else if (el.getRootNode() !== el) {
        return el.getRootNode() as ShadowRoot | Document;
    }
    return null;
}

export function* iterateRoots(el: HTMLElement) {
    if (el.shadowRoot) {
        yield el.shadowRoot;
    }

    let root: HTMLElement | Document | ShadowRoot | null = el;
    while ((root = getRootElement(root)) !== null) {
        // Root won't ever be an HTMLElement, but typescript can't grok that so we do some unsafe type stuff here.
        yield el as unknown as ShadowRoot | Document;
    }
}

export const IsInvoker = <T extends MixinBase>(superClass: T) => {
    class InvokerElement extends superClass implements IInvokerElement {
        @property({ reflect: true, attribute: "invoke-target" })
        invokeTarget: string | null = null;

        @property({ reflect: false, attribute: false })
        invokeTargetElement: HTMLElement | null = null;

        @property({ reflect: true, attribute: "invoke-action" })
        invokeAction: string | null = null;

        private _findInvokeTarget() {
            const idref = this.invokeTarget;
            let target = this.invokeTargetElement;

            if (target) {
                return target;
            }

            if (!idref) {
                return null;
            }

            let root = this.getRootNode() as Document | ShadowRoot;

            do {
                target = root.getElementById(idref);
                if (target) {
                    break;
                }
                root = root.getRootNode() as Document | ShadowRoot;
            } while (root !== document);

            this.invokeTargetElement = target;
            return this.invokeTargetElement;
        }

        invoke(): boolean {
            if (this.ariaDisabled || this.hasAttribute("disabled") || this.inert || this.hasAttribute("inert")) {
                return false;
            }

            const target = this._findInvokeTarget();

            if (!target) {
                return false;
            }

            return target.dispatchEvent(new InvokeEvent({ invoker: this, action: this.invokeAction ?? "" }));
        }

        override attributeChangedCallback(name: string, _old: string | null, value: string | null): void {
            super.attributeChangedCallback(name, _old, value);
            // Clear stale target elements if the target id changes
            if (this.hasUpdated && name === "invoke-target" && _old !== value) {
                this.invokeTargetElement = null;
            }
        }

        override connectedCallback(): void {
            super.connectedCallback();
            this.addEventListener("click", this._invokeHandleClick);
        }

        override disconnectedCallback(): void {
            super.disconnectedCallback();
            this.removeEventListener("click", this._invokeHandleClick);
        }

        private _invokeHandleClick = (e: MouseEvent) => {
            this.invoke();
        };
    }

    return InvokerElement as MixinReturn<T, IInvokerElement>;
};

export const IsInvokable = <T extends MixinBase>(superClass: T) => {
    class InvokableElement extends superClass {
        public invokeCallback(action: string, invoker: HTMLElement) {}

        override connectedCallback(): void {
            super.connectedCallback();
            this.addEventListener("--invoke", this._invokableHandleInvoke);
        }

        override disconnectedCallback(): void {
            super.disconnectedCallback();
            this.removeEventListener("--invoke", this._invokableHandleInvoke);
        }

        private _invokableHandleInvoke = (e: InvokeEvent) => {
            this.invokeCallback(e.action, e.invoker);
        };
    }

    return InvokableElement as MixinReturn<T, InvokableElement>;
};
