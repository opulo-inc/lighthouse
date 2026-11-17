/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { type AppState, type Mode } from "@glimmer/schema/glimmer.dogfood.app.model";

export type { AppState, Mode };

const { store, query, mutate } = create<AppState>("app", {
    mode: "initializing",
});

export { store };

export const actions = {
    async get() {
        return await query<AppState>("get");
    },
    async reloadConfig() {
        return await mutate("reload_config");
    },
    async editSettings() {
        return await mutate("edit_settings");
    },
    async autoconfigureSerialPort() {
        return await mutate("autoconfigure_serial_port");
    },
    async autoconfigureCamera(which: "top" | "bottom") {
        return await mutate("autoconfigure_camera", { which });
    },
    async startSetupWizard() {
        return await mutate("start_setup_wizard");
    },
    async manageProjects() {
        return await mutate("manage_projects");
    },
    async loadProject(name: string) {
        return await mutate("load_project", { name });
    },
    async startSetupPhotonFeederWizard(feeder_name: string) {
        return await mutate("start_setup_photon_feeder_wizard", { feeder_name });
    },
    async startSetupStripFeederWizard(feeder_name: string) {
        return await mutate("start_setup_strip_feeder_wizard", { feeder_name });
    },
    async startPreflight() {
        return await mutate("start_preflight");
    },
    async restartFlight() {
        return await mutate("restart_flight");
    },
    async exitFlight() {
        return await mutate("exit_flight");
    },
    async internalDirectStartFlight() {
        return await mutate("internal_direct_start_flight");
    },
};
