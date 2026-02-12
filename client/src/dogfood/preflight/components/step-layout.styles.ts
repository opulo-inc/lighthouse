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

        &:not(.has-footer)::part(footer) {
            display: none;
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
        grid-template-rows: auto;

        width: 100%;
        height: 100%;
        max-height: 100%;

        &.has-camera {
            grid-template-rows: auto minmax(50%, 1fr);
        }
    }

    [part="content"] {
        overflow: clip auto;

        width: 100%;
        height: 100%;
        padding: var(--spacing-5);

        ::slotted(*) {
            flex-shrink: 0;
        }

        ::slotted(p) {
            width: 100%;
            height: auto;
            margin-block-start: 0;
            margin-block-end: var(--spacing-5);
        }
        ::slotted(img) {
            max-width: 100%;
            max-height: 80vh;
            display: block;
            margin-inline: auto;
            margin-block: var(--spacing-8);
        }
        ::slotted(gl-panel) {
            min-width: var(--size-container-3);
        }
    }

    [part="camera"] {
        width: 100%;
        height: 100%;
    }

    [part="sidebar"] {
        overflow: clip auto;
        width: var(--size-container-3);
        min-width: var(--size-container-2);

        ::slotted(*) {
            width: 100%;
        }
    }

    [part="footer"] {
        gl-button-group {
            align-items: center;
        }
    }
`;
