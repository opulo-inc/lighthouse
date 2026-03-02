/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SemanticColorName } from "@glimmer/design-tokens";

import { mapValues } from "@glimmer/common/object";
import { uppercaseFirstLetter } from "@glimmer/common/string";
import { html, ifDefined, nothing } from "@glimmer/lit";

import { actions } from "../preflight/store";

export type Action = () => Promise<unknown>;

export type Definition = {
    action: Action;
    name?: string;
    label?: string;
    variant?: SemanticColorName;
    location?: "left" | "right";
    icon?: string;
};

export type Definitions<K extends string> = Record<K, Definition>;

type Render = (enabled?: boolean) => unknown;

export type Buttons<K extends string> = Record<K, Render> & {
    cancel: Render;
    cancelAndBusy: () => unknown;
    busyIndicator: () => unknown;
};

type Context = {
    busy: () => boolean;
};

export function defineButtons<K extends string>(definitions: Definitions<K>, context: Context): Buttons<K> {
    const buttons = mapValues(definitions, (definition, key) =>
        build({ name: key, variant: "primary", location: "right", ...definition }, context),
    );

    const cancelButton = build(cancelDef(), context);
    const busyIndicator = () => renderBusy(context);

    const definedButtons = {
        ...buttons,
        cancel: cancelButton,
        busyIndicator,
        cancelAndBusy: () => [cancelButton(), busyIndicator()],
    };

    return definedButtons;
}

function build(definition: Definition, context: Context): Render {
    const actionName = definition.action.name;
    const { name, label, variant, location, action } = {
        name: actionName,
        label: uppercaseFirstLetter(definition.name ?? actionName),
        variant: "primary",
        location: "right",
        ...definition,
    };

    return (enabled: boolean = true) => {
        const isBusy = context.busy();
        const disabled = !enabled || isBusy;

        return html`<gl-button
            slot=${location}
            variant=${variant}
            name=${name}
            ?disabled=${disabled}
            @--button-click=${action}
            icon=${ifDefined(definition.icon)}>
            ${uppercaseFirstLetter(label)}
        </gl-button>`;
    };
}

function cancelDef(): Definition {
    return {
        action: actions.cancel,
        label: "cancel",
        variant: "ghost",
        location: "left",
    };
}

function renderBusy(context: Context): unknown {
    const isBusy = context.busy();
    return isBusy ? html`<gl-button slot="right" variant="ghost" loading inert></gl-button>` : nothing;
}
