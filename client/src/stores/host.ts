/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";
import { getConnection } from "./connection";

export interface HostState {
    system_info?: SystemInfo;
}

export interface SystemInfo {
    hostname: string;
    platform: string;
    python_version: string;
    os_name: string;
    os_version: string;
    kernel_name: string;
    kernel_version: string;
    cpu_name: string;
    cpu_cores: number;
    cpu_freq: number;
    cpu_arch: string;
    memory: number;
    python_info: PythonInfo;
}

export interface PythonInfo {
    platform: string;
    install_scheme: string;
    site_packages: string;
    prefix: string;
    configure_args: string;
    cc: string;
    cxx: string;
    cflags: string;
}

export interface Methods {
    [name: string]: MethodInfo;
}

export interface MethodInfo {
    // TODO: This should be a JSON-schema method.
    [k: string]: unknown;
}

export class HostStore extends Store<HostState> {
    constructor() {
        super();
        this.state = {};
    }

    private get connection() {
        return getConnection();
    }

    public async initialize() {
        await this.systemInfo();
    }

    public async systemInfo(): Promise<SystemInfo> {
        const sysinfo = await this.connection.call<SystemInfo>("host.system_info", []);
        this.state = { system_info: sysinfo };
        return sysinfo;
    }

    public async methods(): Promise<Methods> {
        return await this.connection.call("host.methods", []);
    }
}

export const hostStore = new HostStore();
