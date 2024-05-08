/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { CallError } from "@glimmer/base/jsonrpc";
import { Store } from "../base/store";
import { getConnection } from "./connection";

export interface MachineState {
    connected: boolean;
    port?: string;
    error?: string;
    controller?: ControllerState;
}

export interface ControllerState {
    axes: Record<string, AxisState>;
    firmware_info: string;
    debug_info: string;
    movement_enabled: boolean;
    pumps: Record<string, boolean>;
    valves: Record<string, boolean>;
    lights: Record<string, LightState>;
    pressures: Record<string, number>;
}

export interface AxisState {
    position: string;
    reported_position: string;
    kind: "linear" | "rotational";
    homed: boolean;
}

export interface LightState {
    brightness: number;
    color: [number, number, number];
}

export type PositionReport = Record<string, number>;

export class MachineStore extends Store<MachineState> {
    constructor() {
        super();
        this.state = {
            connected: false,
        };
    }

    private get connection() {
        return getConnection();
    }

    public async initialize() {
        // Subscribe to state changes
        this.connection.subscribe<[MachineState]>("event.machine.state", ([state]) => {
            this.state = state;
        });
        // Request initial state
        await this.status();
    }

    public async status(): Promise<MachineState> {
        // Note: calling machine.status() triggers an "event.machine.state" notification from the server,
        // so there's no need for us to update the state here.
        return await this.connection.call("machine.status");
    }

    async connect(port: string) {
        try {
            await this.connection.call("machine.connect", [port]);
        } catch (err) {
            if (err instanceof CallError) {
                this.state = { connected: false, error: err.message };
            } else {
                throw err;
            }
        }
    }

    public async firmwareInfo(): Promise<string> {
        return await this.connection.call("machine.firmware_info");
    }

    public async debugInfo(): Promise<string> {
        return await this.connection.call("machine.debug_info");
    }

    public async gcode(command: string): Promise<string> {
        return await this.connection.call("machine.gcode", [command]);
    }

    public async home(axes: { x?: boolean; y?: boolean; z?: boolean } = {}): Promise<void> {
        return await this.connection.call("machine.home", axes);
    }
    public async move(
        axes: {
            x?: number;
            y?: number;
            z?: number;
            a?: number;
            b?: number;
        } = {},
    ): Promise<void> {
        return await this.connection.call("machine.move", axes);
    }

    public async finishMoves(): Promise<void> {
        return await this.connection.call("machine.finish_moves");
    }

    public async position(): Promise<PositionReport> {
        return await this.connection.call("machine.position");
    }

    public async enableMovement(): Promise<void> {
        return await this.connection.call("machine.enable_movement");
    }

    public async disableMovement(): Promise<void> {
        return await this.connection.call("machine.disable_movement");
    }

    public async setLight(
        which: string,
        brightness: number,
        color: [number, number, number] = [255, 255, 255],
    ): Promise<void> {
        return await this.connection.call("machine.set_light", {
            which,
            brightness,
            color,
        });
    }

    public async enablePump(which: string): Promise<void> {
        return await this.connection.call("machine.enable_pump", {
            which,
        });
    }

    public async disablePump(which: string): Promise<void> {
        return await this.connection.call("machine.disable_pump", {
            which,
        });
    }

    public async enableValve(which: string): Promise<void> {
        return await this.connection.call("machine.enable_valve", {
            which,
        });
    }

    public async disableValve(which: string): Promise<void> {
        return await this.connection.call("machine.disable_valve", {
            which,
        });
    }

    public async pressure(which: string): Promise<number> {
        return await this.connection.call("machine.pressure", {
            which,
        });
    }
}

export const machineStore = new MachineStore();

export function makeExampleState(): MachineState {
    return {
        connected: true,
        controller: {
            axes: {
                x: { position: "100", reported_position: "0", homed: false, kind: "linear" },
                y: { position: "200", reported_position: "0", homed: false, kind: "linear" },
                z: { position: "50", reported_position: "0", homed: false, kind: "linear" },
                a: { position: "180", reported_position: "0", homed: false, kind: "rotational" },
                b: { position: "-180", reported_position: "0", homed: false, kind: "rotational" },
            },
            firmware_info: "Example firmware",
            debug_info: "",
            movement_enabled: true,
            pumps: { left: true, right: false },
            valves: { left: false, right: true },
            lights: { top: { brightness: 1.0, color: [255, 0, 0] }, bottom: { brightness: 1.0, color: [0, 0, 255] } },
            pressures: { left: 123, right: 356 },
        },
    };
}
