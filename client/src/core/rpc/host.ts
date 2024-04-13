/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Connection } from "../../base/jsonrpc/connection";

export class HostRPC {
    constructor(public connection: Connection) {}

    public async systemInfo(): Promise<SystemInfo> {
        return (await this.connection.call(
            "host.system_info",
            [],
        )) as SystemInfo;
    }

    public async methods() {
        return (await this.connection.call("host.system_info", [])) as Methods;
    }
}

export interface SystemInfo {
    readonly hostname: string;
    readonly platform: string;
    readonly python_version: string;
    readonly os_name: string;
    readonly os_version: string;
    readonly kernel_name: string;
    readonly kernel_version: string;
    readonly cpu_name: string;
    readonly cpu_cores: number;
    readonly cpu_freq: number;
    readonly cpu_arch: string;
    readonly memory: number;
    readonly python_info: PythonInfo;
}

export interface PythonInfo {
    readonly platform: string;
    readonly install_scheme: string;
    readonly site_packages: string;
    readonly prefix: string;
    readonly configure_args: string;
    readonly cc: string;
    readonly cxx: string;
    readonly cflags: string;
}

export interface Methods {
    readonly [name: string]: MethodInfo;
}

export interface MethodInfo {
    // TODO: This should be a JSON-schema method.
    readonly [k: string]: unknown;
}
