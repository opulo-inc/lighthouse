/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type TemplateResult } from "lit";
import type { DeferredPromise } from "../../../base/async";
import { Disposables } from "../../../base/disposable";
import { ConnectionStub } from "../../../base/jsonrpc";
import type { Glimmer } from "../../../core/glimmer";

export interface GalleryContext {
    glimmer: Glimmer;
    connection: ConnectionStub;
    disposables: Disposables;
    renderComplete: DeferredPromise<void>;
}

export interface GalleryEntry {
    setup?(context: GalleryContext): void | Promise<void>;
    teardown?(context: GalleryContext): void | Promise<void>;
    render(): TemplateResult;
    afterRender?(context: GalleryContext): void | Promise<void>;
}

export type GalleryEntries = Record<string, GalleryEntry>;
