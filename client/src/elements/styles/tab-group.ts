/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "lit";

/**
 * <sl-tab-group> additional styles.
 *
 * Note: due to the limitations on ::part and ::slotted combinations (see
 * https://github.com/w3c/csswg-drafts/issues/3896) and because <sl-tab-group>
 * doesn't play nicely with being subclassed (as it checks specifically for the
 * tag name sl-tab-group), this is the easiest way to accomplish this.
 */
export default css`
    /* Allows a tab group to take up the full size of its container and scroll
    on overflow.

    */
    sl-tab-group.expand-and-scroll {
        background: orange;
        height: 100%;
        width: 100%;
        max-height: 100%;
        max-width: 100%;

        &::part(base) {
            height: 100%;
            background: teal;
        }

        /* This element contains the actual scrollbars */
        &::part(body) {
            height: 100%;
            width: 100%;
            max-height: 100%;
            max-width: 100%;
            background: orange;
        }

        & sl-tab-panel {
            background: royalblue;
            min-height: 100%;

            &::part(base) {
                /* This allows the contents of the tab panel to dictate the
                width/height */
                display: contents;
            }

            &.expand {
                width: 100%;
                height: 100%;
            }
        }
    }
`;
