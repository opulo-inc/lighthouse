/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";

export type RootState = unknown;

export class RootStore extends Store<RootState> {
    constructor() {
        super();
        this.state = {};
    }

    public initialize() {}
}

export const rootStore = new RootStore();
