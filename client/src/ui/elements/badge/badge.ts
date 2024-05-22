/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, booleanAttribute, element, html } from "@glimmer/base/lit";
import type { SemanticColorName } from "@glimmer/ui/design-tokens";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./badge.styles";

@element
export class GlBadge extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    variant: SemanticColorName = "primary";

    @booleanAttribute()
    quiet: boolean = false;

    @booleanAttribute()
    pill: boolean = false;

    @booleanAttribute()
    pulse: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
