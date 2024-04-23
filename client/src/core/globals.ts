/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { Glimmer } from "./glimmer";

let glimmerInstance: Glimmer | null;

export function getGlimmer(): Glimmer {
    if (!glimmerInstance) {
        glimmerInstance = new Glimmer();
    }
    return glimmerInstance;
}

export function setGlimmer(instance: Glimmer) {
    glimmerInstance = instance;
}
