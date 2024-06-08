/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables } from "@glimmer/base/disposable";
import { ConnectionStub, type Request, type StubCallback } from "@glimmer/base/jsonrpc";
import { type TemplateResult } from "@glimmer/base/lit";
import type { Glimmer } from "@glimmer/core";
import type { GlGallery } from "./gallery";

export interface GalleryContext {
    host: GlGallery;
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
