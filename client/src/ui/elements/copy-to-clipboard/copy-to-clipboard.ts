/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, attribute, element, html, state } from "@glimmer/base/lit";
import "../button";
import styles from "./copy-to-clipboard.styles";

@element
export class GlCopyToClipboard extends LitElement {
    static override styles = [styles];

    /** The text to copy to the clipboard */
    @attribute({ reflect: false })
    value = "";

    /**
     * An id or element that references an element in the same document from which data will be copied.
     * If both this and `value` are present, this value will take precedence. By default, the target element's
     * `textContent` will be copied, to copy an attribute or property, use target-property / target-attribute
     */
    @attribute({ reflect: false }) target: string | HTMLElement = "";
    @attribute({ reflect: false }) targetAttribute: string | null = null;
    @attribute({ reflect: false }) targetProperty: string | null = null;

    @state()
    _copying: boolean = false;

    override render() {
        return html`<gl-button
            title="Copy to clipboard"
            action
            variant=${this._copying ? "success" : "ghost"}
            icon=${this._copying ? "check" : "content_copy"}
            @click=${this._handleClick}></gl-button>`;
    }

    private async _handleClick() {
        let target;

        if (this.target) {
            if (this.target instanceof HTMLElement) {
                target = this.target;
            } else {
                const root = this.getRootNode() as Document | ShadowRoot;
                target = root.getElementById(this.target);
            }
        }

        let value = this.value;

        if (target) {
            if (this.targetAttribute) {
                value = target.getAttribute(this.targetAttribute) ?? "";
            } else if (this.targetProperty) {
                value = (target as unknown as Record<string, string>)[this.targetProperty] ?? "";
            } else {
                value = target.textContent ?? "";
            }
        }

        await navigator.clipboard.writeText(value);

        this._copying = true;

        window.setTimeout(() => {
            this._copying = false;
        }, 500);
    }
}
