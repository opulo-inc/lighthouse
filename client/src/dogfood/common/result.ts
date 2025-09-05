/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "./exception-info";

export type Result<V = unknown, E = ExceptionInfo> = {
    value?: V | null;
    error?: E | null;
};
