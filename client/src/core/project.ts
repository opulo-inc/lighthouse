/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/base/store";
import { getConnection } from "./connection";

export interface ProjectState {
    version: string;
    name: string;
    part_defns: Record<string, PartDefn>;
}

export interface Dimension3d {
    x: string;
    y: string;
    z: string;
}

export interface PartDefn {
    ulid: string;
    name: string;
    description: string;
    package: string;
    part_no: string;
    dimensions: Dimension3d;
    fields: Record<string, string>;
    bottom_vision_script: string;
}

export class ProjectStore extends Store<ProjectState> {
    constructor() {
        super();
    }

    private get connection() {
        return getConnection();
    }

    public async initialize() {
        // Request initial state
        await this.status();
    }

    public async status(): Promise<ProjectState | null> {
        this.state = await this.connection.call("project.status");
        return this.state;
    }
}

export const projectStore = new ProjectStore();
