/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement } from "@glimmer/base/lit";
import { getGlimmer, type Glimmer } from "@glimmer/core";
import styles from "./glimmer-element.styles";

/** Unique symbols for the unctions on GlimmerElements, to avoid namespace issues. */
export const glimmer = Symbol("glimmer");

/**
 * Base element for all Glimmer UI elements.
 */
export class GlimmerElement extends LitElement {
    static override styles = [styles];
    protected get [glimmer](): Glimmer {
        return getGlimmer();
    }
}
