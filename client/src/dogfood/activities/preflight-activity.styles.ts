/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    main {
        width: 100%;
        min-width: var(--size-container-5);
        max-width: var(--size-container-6);
        padding: var(--spacing-3);
        display: grid;
        place-items: center;

        .step {
            width: 100%;
            border-color: transparent;

            p {
                min-height: var(--spacing-8);
            }

            .nozzle-offsets {
                display: grid;
                width: fit-content;
                grid-template-columns: 1fr 1fr 1fr min-content;
                column-gap: var(--spacing-4);

                label {
                    font-weight: var(--font-weight-bold);
                }

                span {
                    text-align: right;
                }
            }

            .pick-locations {
                display: grid;
                width: fit-content;
                grid-template-columns: 1fr 1fr 1fr 1fr 1fr min-content;
                column-gap: var(--spacing-4);

                label {
                    font-weight: var(--font-weight-bold);
                }

                span {
                    text-align: right;
                }
            }
        }
    }

    .step-image figure {
        display: grid;
        place-items: center;

        width: 100%;
        aspect-ratio: 16 / 9;
        margin: 0;

        background: var(--color-purple-300);

        &.loading {
            content: "loading...";
        }

        img {
            width: 100%;
            max-width: 100%;
            height: auto;
            object-fit: contain;
        }
    }
`;
