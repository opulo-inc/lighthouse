/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "./message";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gl-message>This is the ritual to lead you on.</gl-message>
                <gl-message icon="stars">
                    This is the ritual to lead you on.<br />
                    Your friends will meet him when you're gone.
                    <gl-button slot="actions">Action</gl-button>
                </gl-message>
                <gl-message variant="primary">This is the ritual to lead you on.</gl-message>
                <gl-message variant="secondary">This is the ritual to lead you on.</gl-message>
                <gl-message variant="accent">This is the ritual to lead you on.</gl-message>
                <gl-message variant="danger">This is the ritual to lead you on.</gl-message>
                <gl-message variant="success">This is the ritual to lead you on.</gl-message>
                <gl-message variant="ghost">This is the ritual to lead you on.</gl-message>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
