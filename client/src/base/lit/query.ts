/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type LitElement } from "./aliases";

/**
 * Aliases/shortcuts for the functionality found in Lit's `@query*` decorators,
 * just implemented as standalone functions so they can be used outside of the
 * element itself.
 */

export const LitElementQuery = {
    query<E = HTMLElement | null>(el: LitElement, selector: string): E {
        return (el.renderRoot?.querySelector(selector) ?? null) as E;
    },
    async queryAsync<E = HTMLElement | null>(el: LitElement, selector: string): Promise<E> {
        await el.updateComplete;
        return this.query(el, selector);
    },
    queryAll<E extends Element = Element>(el: LitElement, selector: string): NodeListOf<E> {
        return (el.renderRoot ?? document.createDocumentFragment()).querySelectorAll<E>(selector);
    },
    queryAssignedElements<V extends Array<Element>>(
        el: LitElement,
        options: { slot?: string; selector?: string; flatten?: boolean } = {},
    ): V {
        const { slot, selector } = options;
        const slotSelector = `slot${slot ? `[name=${slot}]` : ":not([name])"}`;
        const slotEl = el.renderRoot?.querySelector<HTMLSlotElement>(slotSelector);
        const elements = slotEl?.assignedElements(options) ?? [];
        const filtered = selector === undefined ? elements : elements.filter((node) => node.matches(selector));
        return filtered as V;
    },
    queryAssignedNodes<V extends Array<Node>>(el: LitElement, options: { slot?: string; flatten?: boolean } = {}): V {
        const { slot } = options;
        const slotSelector = `slot${slot ? `[name=${slot}]` : ":not([name])"}`;
        const slotEl = el.renderRoot?.querySelector<HTMLSlotElement>(slotSelector);
        const nodes = slotEl?.assignedNodes(options) ?? [];
        return nodes as V;
    },
};

document.querySelectorAll;
