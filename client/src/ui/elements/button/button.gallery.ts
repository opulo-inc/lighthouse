/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./button";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gl-columns>
                    <gl-stack>
                        <gl-button>Normal</gl-button>
                        <gl-button disabled>Disabled</gl-button>
                        <gl-button variant="accent">Accent</gl-button>
                        <gl-button variant="secondary">Secondary</gl-button>
                        <gl-button variant="negative">Negative</gl-button>
                        <gl-stack horizontal>
                            <gl-button icon="home"></gl-button>
                            <gl-button disabled icon="home"></gl-button>
                            <gl-button variant="accent" icon="home"></gl-button>
                            <gl-button variant="secondary" icon="home"></gl-button>
                            <gl-button variant="negative" icon="home"></gl-button>
                        </gl-stack>
                    </gl-stack>
                    <gl-stack>
                        <gl-button quiet>Normal</gl-button>
                        <gl-button quiet disabled>Disabled</gl-button>
                        <gl-button quiet variant="accent">Accent</gl-button>
                        <gl-button quiet variant="secondary">Secondary</gl-button>
                        <gl-button quiet variant="negative">Negative</gl-button>
                        <gl-stack horizontal>
                            <gl-button quiet icon="home"></gl-button>
                            <gl-button quiet disabled icon="home"></gl-button>
                            <gl-button quiet variant="accent" icon="home"></gl-button>
                            <gl-button quiet variant="secondary" icon="home"></gl-button>
                            <gl-button quiet variant="negative" icon="home"></gl-button>
                        </gl-stack>
                    </gl-stack>
                </gl-columns>
                <gl-columns>
                    <gl-stack horizontal spacing="xs">
                        <gl-text-input value="example text"></gl-text-input>
                        <gl-button>Normal</gl-button>
                    </gl-stack>
                </gl-columns>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
