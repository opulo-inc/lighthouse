/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { query } from "lit/decorators.js";
import { IsFormAssociated, getFormValue, updateFormValue } from "./form-associated";
import type { MixinBase, MixinReturn } from "./mixin";
import { noChange, type ElementPart } from "lit";
import { Directive, PartType, directive, type DirectiveParameters, type PartInfo } from "lit/directive.js";

/**
 * SubForm mixin
 *
 * References:
 * - https://css-tricks.com/creating-custom-form-controls-with-elementinternals/
 */

/** Unique symbol to access the sub form of an element. */
export const subForm = Symbol("subForm");

/** Unique symbol for the form change callback */
export const subFormChangedCallback = Symbol("subFormChangedCallback");

export type SubFormChangedCallbackOptions = {
    emitChange?: boolean;
};

/**
 * Mixin for CustomElements that contain a <form> element and want to provide
 * that data to a host form.
 *
 * This allows nesting forms and creating rich form controls by composing
 * multiple controls together.
 *
 * @example
 * ```ts
 * class TimeInput extends HasSubForm(LitElement) {
 *     override render() {
 *         return html`<form ${subform()}>
 *             <input type="number" name="hour" min="1" max="12" step="1" value="12" />
 *             <input type="number" name="minute" min="0" max="59" step="1" value="30" />
 *         </form>`;
 *     }
 * }
 * ```
 */

export const HasSubForm = <T extends MixinBase>(superClass: T) => {
    class HasSubForm extends IsFormAssociated(superClass) {
        @query("form")
        readonly [subForm]!: HTMLFormElement | null;

        override [getFormValue](): FormData | null {
            const f = this[subForm];

            if (!f) {
                return null;
            }

            const data = new FormData(f);

            if (!this.name) {
                return data;
            }

            const namespacedData = new FormData();

            for (const [k, v] of data.entries()) {
                namespacedData.append(`${this.name}.${k}`, v);
            }

            return namespacedData;
        }

        /**
         * A callback that's invoked whenever the subform's value changes due
         * *user* action. By default, this calls [updateFormValue];
         */
        [subFormChangedCallback](options: SubFormChangedCallbackOptions = { emitChange: true }) {
            this[updateFormValue]();

            if (options.emitChange) {
                this.dispatchEvent(new Event("change", { bubbles: true }));
            }
        }
    }

    return HasSubForm as MixinReturn<T, HasSubForm>;
};

type HasSubFormInstance = InstanceType<ReturnType<typeof HasSubForm>>;

/**
 * Directive that handles capturing a <form>'s change and submit events and
 * updating the host HasSubForm element.
 */
class SubFormDirective extends Directive {
    #listened = new WeakSet<Element>();

    constructor(partInfo: PartInfo) {
        super(partInfo);
        if (partInfo.type != PartType.ELEMENT) {
            throw new Error("subForm must be applied to an element");
        }
    }

    override update(part: ElementPart, args: DirectiveParameters<this>) {
        const el = part.element as HTMLFormElement;

        if (el.tagName != "FORM") {
            throw new Error(`subform must be applied to a <form> element, not a <${el.tagName.toLowerCase()}> element`);
        }

        // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
        const host = part.options!.host! as HasSubFormInstance;

        // Don't attach duplicate event listeners
        if (this.#listened.has(el)) {
            return noChange;
        }
        this.#listened.add(el);

        el.addEventListener("submit", (e) => {
            e.preventDefault();
            host[subFormChangedCallback]({ emitChange: true });
        });
        el.addEventListener("change", (e) => {
            host[subFormChangedCallback]({ emitChange: true });
        });
        el.addEventListener("sl-change", (e) => {
            host[subFormChangedCallback]({ emitChange: true });
        });

        return noChange;
    }

    override render() {
        return noChange;
    }
}

/**
 * Directive that wires up a <form> element into a HasSubForm instance.
 */
export const subform = directive(SubFormDirective);
