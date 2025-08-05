/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { attribute, booleanAttribute, css, element, html, unsafeCSS } from "@glimmer/lit";

@element
export class GlContainAspectRatio extends GlimmerElement {
    /**
     * `object-fit` for everyone.
     *
     * CSS has a really cool `object-fit` property for *replaced elements* (like images and videos), but this doesn't
     * do us any good for every other element. `<gl-contain-aspect-ratio>` brings `object-fit` to all through admittedly
     * devilish means.
     *
     * This is critically useful for Glimmer's camera preview controls. We're not just showing an image, we're showing
     * a complex component with overlays, multiple images, and interactivity. This is used to contain all of that into
     * a 16:9 box that can scale smoothly with the containing element.
     *
     * See the layout gallery for examples.
     *
     * Refs:
     * - [object-fit](https://developer.mozilla.org/en-US/docs/Web/CSS/object-fit)
     * - [crazy-ass hack](https://stackoverflow.com/questions/79357926/is-there-something-like-object-fit-contain-for-non-replaced-elements)
     */
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
                overflow: clip;
                contain: content;
            }

            ::slotted(*) {
                display: block;
                max-width: 100%;
                max-height: 100%;
            }

            [part="root"] {
                display: block;
                width: 100%;
                height: 100%;
                container: containment / size;
                overflow: clip;

                [part="wrapper"] {
                    width: 100%;
                    height: 100%;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    flex-direction: column;

                    [part="contained"] {
                        aspect-ratio: var(--aspect-ratio);
                        flex-grow: 1;
                        overflow: clip;
                        max-width: 100%;
                        max-height: 100%;
                        display: grid;
                        place-items: center;
                    }
                }
            }

            :host([debug]) {
                ::slotted(*) {
                    background-color: var(--color-yellow-800);
                }

                [part="root"] {
                    background: var(--color-fuchsia-100);
                    --pattern-direction: 0deg;
                    --pattern-front: var(--color-purple-500);
                    --pattern-back: var(--color-zinc-200);
                    --pattern-size: 80px;
                    --pattern-line-size: 1px;

                    [part="wrapper"] {
                        ${linePattern()};

                        [part="contained"] {
                            --pattern-front: var(--color-purple-500);
                            --pattern-back: var(--color-pink-800);
                            --pattern-size: 40px;
                            ${gridPattern()};
                        }
                    }
                }
            }
        `,
    ];

    @attribute()
    aspectRatio: string = "16/9";

    @booleanAttribute()
    debug: boolean = false;

    private attachedAspectRatio: string | null = null;
    private attachedStyleSheet: CSSStyleSheet | null = null;

    private updateStyleSheet(aspectRatio: string) {
        /* This is needed since we can't use CSS variables in `@container containment (aspect-ratio < ...)`, so we
           instead generate a small stylesheet to handle that. */

        /* Don't update if the aspect ratio is the same as the already attached sheet */
        if (aspectRatio == this.attachedAspectRatio) {
            return;
        }
        const root = this.shadowRoot;
        if (!root) {
            throw Error("no shadow root");
        }

        /* Remove the old sheet */
        root.adoptedStyleSheets = root.adoptedStyleSheets.filter((s) => s !== this.attachedStyleSheet);

        const sheet = this.generateStyleSheet(aspectRatio);
        const styleSheet = sheet.styleSheet;
        if (!styleSheet) {
            throw Error("could not create stylesheet");
        }

        root.adoptedStyleSheets.push(styleSheet);

        this.attachedAspectRatio = aspectRatio;
        this.attachedStyleSheet = styleSheet;
    }

    private generateStyleSheet(aspectRatio: string) {
        return css`
            :host {
                --aspect-ratio: ${unsafeCSS(aspectRatio)};
            }

            @container containment (aspect-ratio < ${unsafeCSS(aspectRatio)}) {
                [part="root"] [part="wrapper"] {
                    flex-direction: row;
                    --pattern-direction: 90deg;
                    --pattern-front: var(--color-green-500);
                }
            }
        `;
    }

    protected override render() {
        this.updateStyleSheet(this.aspectRatio);
        return html`<div part="root">
            <div part="wrapper">
                <div part="contained">
                    <slot></slot>
                </div>
            </div>
        </div>`;
    }
}

function linePattern() {
    return unsafeCSS`
        background:
            0 0 / var(--pattern-size) var(--pattern-size) repeating-linear-gradient(
                var(--pattern-direction),
                var(--pattern-front),
                var(--pattern-front) var(--pattern-line-size),
                var(--pattern-back) var(--pattern-line-size),
                var(--pattern-back)
            );
    `;
}

function gridPattern() {
    return unsafeCSS`
        background:
            0 0 / var(--pattern-size) var(--pattern-size) repeating-linear-gradient(
                0deg,
                var(--pattern-front),
                var(--pattern-front) var(--pattern-line-size),
                var(--color-transparent) var(--pattern-line-size),
                var(--color-transparent)
            ),
            0 0 / var(--pattern-size) var(--pattern-size) repeating-linear-gradient(
                90deg,
                var(--pattern-front),
                var(--pattern-front) var(--pattern-line-size),
                var(--pattern-back) var(--pattern-line-size),
                var(--pattern-back)
            );`;
}
