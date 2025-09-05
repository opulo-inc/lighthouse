/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SemanticColorName } from "@glimmer/design-tokens";

import { mapValues } from "@glimmer/common/object";
import { uppercaseFirstLetter } from "@glimmer/common/string";
import { SelectorController, type ISelector, type IStore } from "@glimmer/common/yrsa";
import type { ButtonClickEvent } from "@glimmer/elements";
import { html, nothing, ReactiveElement, type ReactiveControllerHost } from "@glimmer/lit";

type ButtonDefinition<ActionName> = {
    action: ActionName;
    name?: string;
    variant?: SemanticColorName;
    location?: "left" | "right";
};

type Store<ActionName extends string = string> = IStore<
    {
        [K in ActionName]: () => Promise<void>;
    } & {
        cancel: () => Promise<void>;
        busy?: boolean;
    }
>;

export class Buttons<ButtonKey extends string, ActionName extends string> {
    public readonly definitions: Record<ButtonKey, Required<ButtonDefinition<ActionName>>>;
    private _selectBusy: ISelector<boolean>;

    constructor(
        public readonly host: ReactiveElement & ReactiveControllerHost,
        public readonly store: Store<ActionName>,
        definitions: Record<ButtonKey, ButtonDefinition<ActionName>>,
    ) {
        definitions = {
            cancel: {
                name: "cancel",
                action: "cancel",
                variant: "ghost",
                location: "left",
            },
            ...definitions,
        };

        this.definitions = mapValues(definitions, (partialDefinition, key) => {
            return { name: key, variant: "primary", location: "right", ...partialDefinition };
        });

        this._selectBusy = store.select(({ busy }) => !!busy);
        new SelectorController(host, this._selectBusy);
    }

    public render = (buttons: Partial<Record<ButtonKey, boolean>> = {}) => {
        const busy = this._selectBusy.get();

        buttons = {
            cancel: true,
            ...buttons,
        };

        const rendered = Object.entries(buttons).map(([key, enabled]) => {
            const definition = this.definitions[key as ButtonKey];
            return renderButton(definition, { enabled: enabled as boolean, busy }, this.handleButtonClick);
        });

        const busyIndicator = busy ? html`<gl-button slot="right" variant="ghost" loading inert></gl-button>` : nothing;

        return html`${busyIndicator} ${rendered}`;
    };

    public handleButtonClick = async ({ source: { name } }: ButtonClickEvent) => {
        return await this.store.get()[name as ActionName]();
    };
}

type RenderButtonOptions = { enabled?: boolean; busy?: boolean };

function renderButton(
    { name, action, variant, location }: Required<ButtonDefinition<string>>,
    { enabled, busy }: Required<RenderButtonOptions>,
    callback: (e: ButtonClickEvent) => unknown,
) {
    const disabled = !enabled || busy;

    return html`<gl-button
        slot=${location}
        variant=${variant}
        name=${action}
        ?disabled=${disabled}
        @--button-click=${callback}>
        ${uppercaseFirstLetter(name)}
    </gl-button>`;
}
