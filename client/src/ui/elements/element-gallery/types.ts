/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type TemplateResult } from "lit";
import { Disposables } from "../../../base/disposable";
import { ConnectionStub, type Request, type Response } from "../../../base/jsonrpc";
import type { Glimmer } from "../../../core/glimmer";

export interface GalleryContext {
    glimmer: Glimmer;
    connection: ConnectionStub;
    disposables: Disposables;
    stub: (method: string, callback: (request: Request) => Response) => void;
    notify: (request: Request) => void;
}

export interface GalleryEntry {
    setup?(context: GalleryContext): void | Promise<void>;
    render(context: GalleryContext): TemplateResult;
    afterRender?(context: GalleryContext): void | Promise<void>;
}

export type GalleryEntries = Record<string, GalleryEntry>;
