/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { LitElement } from "./aliases";

/** Typing for LitElement mixins */

export type MixinBase<ExpectedBase extends LitElement = LitElement> = new (...args: any[]) => ExpectedBase;
export type MixinReturn<MixinBase, MixinClass = object> = (new (...args: any[]) => MixinClass) & MixinBase;
