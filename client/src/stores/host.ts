/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { getConnection, selectConnectionReady } from "./connection";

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

export type HostState = {
    systemInfo: SystemInfo | null;
    methods: Methods | null;
    getSystemInfo: () => Promise<SystemInfo>;
    getMethods: () => Promise<Methods>;
};

export const hostStore = create<HostState>(({ get, set }) => {
    // When the client connects to the host successfully, get the host system info.
    selectConnectionReady.subscribe((state, previous) => {
        if (state && !previous) {
            void get().getSystemInfo();
        }
    });

    const getSystemInfo = async () => {
        const systemInfo = await getConnection().call<SystemInfo>("host.system_info", []);
        set({ systemInfo });
        return systemInfo;
    };
    const getMethods = async () => {
        const methods = await getConnection().call<Methods>("host.methods", []);
        set({ methods });
        return methods;
    };

    return {
        systemInfo: null,
        methods: null,
        getSystemInfo,
        getMethods,
    };
});
