/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type TemplateResult } from "lit";
import { Disposables } from "../../../base/disposable";
import { ConnectionStub, type Request } from "../../../base/jsonrpc";
import type { StubCallback } from "../../../base/jsonrpc/connection-stub";
import type { Glimmer } from "../../../core/glimmer";

export interface GalleryContext {
    glimmer: Glimmer;
    connection: ConnectionStub;
    disposables: Disposables;
    stub: <T>(method: string, callback: StubCallback<T>) => void;
    notify: (request: Request) => void;
}

export interface GalleryEntry {
    setup?(context: GalleryContext): void | Promise<void>;
    render(context: GalleryContext): TemplateResult;
    afterRender?(context: GalleryContext): void | Promise<void>;
}

export type GalleryEntries = Record<string, GalleryEntry>;
