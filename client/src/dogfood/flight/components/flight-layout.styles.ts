/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        overflow: hidden;
        display: grid;
        place-items: center;

        width: 100%;
        min-width: var(--size-container-5);
        height: 100%;
    }

    [part="container"] {
        overflow: hidden;
        width: 100%;
        height: 100%;

        &::part(body) {
            overflow-y: auto;
            padding: 0;
        }
    }

    [part="body"] {
        overflow: hidden;
        width: 100%;
        height: 100%;
    }

    [part="main"] {
        overflow: clip;
        display: grid;
        grid-template-columns: 1fr;
        grid-template-rows: auto 1fr;
        place-content: center;

        width: 100%;
        height: 100%;
        max-height: 100%;

        &:not(:has([part="content"])) {
            grid-template-rows: 1fr;
        }
    }

    [part="content"] {
        overflow: clip auto;
        place-items: center;

        width: 100%;
        height: auto;
        padding: var(--spacing-5);

        ::slotted(p) {
            width: 100%;
            height: auto;
            margin-block: 0;
        }
        ::slotted(img) {
            max-width: 100%;
        }
        ::slotted(gl-panel) {
            min-width: var(--size-container-3);
        }
    }

    [part="controls"] {
    }

    [part="camera"] {
        flex-shrink: 0;
        width: 100%;
        height: 100%;
    }

    [part="sidebar"] {
        overflow: clip auto;
        width: var(--size-container-3);

        ::slotted(*) {
            width: 100%;
        }
    }
`;
