/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, property } from "@glimmer/base/lit";
import type { SemanticColorName } from "@glimmer/ui/design-tokens";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./badge.styles";

@customElement("gl-badge")
export class GlBadge extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ type: String, reflect: true })
    variant: SemanticColorName = "primary";

    @property({ type: Boolean, reflect: true })
    quiet: boolean = false;

    @property({ type: Boolean, reflect: true })
    pill: boolean = false;

    @property({ type: Boolean, reflect: true })
    pulse: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
