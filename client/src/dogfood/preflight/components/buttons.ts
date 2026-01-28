/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SemanticColorName } from "@glimmer/design-tokens";

import { mapValues } from "@glimmer/common/object";
import { uppercaseFirstLetter } from "@glimmer/common/string";
import { SelectorController } from "@glimmer/common/yrsa";
import { html, LitElement, nothing } from "@glimmer/lit";

import { hostStore } from "../../stores";
import { actions } from "../preflight/store";

type ButtonAction = () => Promise<unknown>;

type PartialButtonDefinition = {
    action: ButtonAction;
    name?: string;
    title?: string;
    variant?: SemanticColorName;
    location?: "left" | "right";
};

export type Buttons<K extends string> = Record<K, RenderButton> & {
    cancelAndBusy: () => unknown;
    cancel: RenderButton;
    busyIndicator: () => unknown;
};

export function makeButtons<K extends string>(
    host: LitElement,
    definitions: Record<K, Omit<PartialButtonDefinition, "name">>,
): Buttons<K> {
    new SelectorController(host, hostStore.leaves.busy());

    const buttons = mapValues(definitions, (definition, key) =>
        makeButton({ name: key, variant: "primary", location: "right", ...definition }),
    );

    const cancelButton = makeButton(cancelButtonDefinition());

    return {
        ...buttons,
        cancelAndBusy: () => [cancelButton(), renderRusyIndicator()],
        cancel: cancelButton,
        busyIndicator: renderRusyIndicator,
    };
}
export type RenderButton = (enabled?: boolean) => unknown;

export function makeButton(definition: PartialButtonDefinition): RenderButton {
    const actionName = definition.action.name;
    const { name, title, variant, location, action } = {
        name: actionName,
        title: uppercaseFirstLetter(definition.name ?? actionName),
        variant: "primary",
        location: "right",
        ...definition,
    };

    return (enabled: boolean = true) => {
        const isBusy = hostStore.get().busy;
        const disabled = !enabled || isBusy;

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

function cancelButtonDefinition(): PartialButtonDefinition {
    return {
        action: actions.cancel,
        title: "cancel",
        variant: "ghost",
        location: "left",
    };
}

function renderRusyIndicator(): unknown {
    const isBusy = hostStore.get().busy;
    return isBusy ? html`<gl-button slot="right" variant="ghost" loading inert></gl-button>` : nothing;
}
