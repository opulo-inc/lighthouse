/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SemanticColorName } from "@glimmer/design-tokens";

import { mapValues } from "@glimmer/common/object";
import { uppercaseFirstLetter } from "@glimmer/common/string";
import { isFunction } from "@glimmer/common/types";
import { html, nothing } from "@glimmer/lit";

type ButtonAction = () => Promise<void>;

type PartialButtonDefinition = {
    action: ButtonAction;
    name?: string;
    title?: string;
    variant?: SemanticColorName;
    location?: "left" | "right";
    isBusy?: () => boolean;
};

export type Buttons<K extends string> = Record<K, RenderButton> & {
    busyIndicator: () => unknown;
};

export function makeButtons<K extends string>(
    definitions: Record<K, Omit<PartialButtonDefinition, "name" | "isBusy">>,
    isBusy: () => boolean = () => false,
): Buttons<K> {
    const buttons = mapValues(definitions, (definition, key) =>
        makeButton({ name: key, variant: "primary", location: "right", isBusy, ...definition }),
    );

    return {
        ...buttons,
        busyIndicator: () => renderRusyIndicator(isBusy),
    };
}
export type RenderButton = (enabled?: boolean) => unknown;

export function makeButton(definition: PartialButtonDefinition): RenderButton {
    const actionName = definition.action.name;
    const { name, title, variant, location, isBusy, action } = {
        name: actionName,
        title: uppercaseFirstLetter(definition.name ?? actionName),
        variant: "primary",
        location: "right",
        isBusy: () => false,
        ...definition,
    };

    return (enabled: boolean = true) => {
        const disabled = !enabled || isBusy();

        return html`<gl-button
            slot=${location}
            variant=${variant}
            name=${name}
            ?disabled=${disabled}
            @--button-click=${action}>
            ${uppercaseFirstLetter(title)}
        </gl-button>`;
    };
}

export function cancelButtonDefinition(cancel: ButtonAction): PartialButtonDefinition {
    return {
        action: cancel,
        title: "cancel",
        variant: "ghost",
        location: "left",
    };
}

export function renderRusyIndicator(isBusy: boolean | (() => boolean)): unknown {
    if (isFunction(isBusy)) {
        isBusy = isBusy();
    }
    return isBusy ? html`<gl-button slot="right" variant="ghost" loading inert></gl-button>` : nothing;
}
