/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";

// eslint-disable-next-line @typescript-eslint/ban-types
export type RootState = {};

export class RootStore extends Store<RootState> {
    constructor() {
        super();
        this.state = {};
    }

    public initialize() {}
}

export const rootStore = new RootStore();
