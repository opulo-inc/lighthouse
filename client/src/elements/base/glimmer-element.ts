/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement } from "@glimmer/lit";
import styles from "./glimmer-element.styles";

/**
 * Base element for all Glimmer UI elements.
 */
export class GlimmerElement extends LitElement {
    static override styles = [styles];
}
