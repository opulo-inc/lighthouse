/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Connection } from "../../base/jsonrpc/connection";

export class MachineRPC {
    constructor(public connection: Connection) {}

    public async status(): Promise<MachineStatus> {
        return (await this.connection.call("machine.status")) as MachineStatus;
    }

    public async connect(port: string): Promise<void> {
        return (await this.connection.call("machine.connect", [port])) as void;
    }

    public async firmwareInfo(): Promise<string> {
        return (await this.connection.call("machine.firmware_info")) as string;
    }

    public async debugInfo(): Promise<string> {
        return (await this.connection.call("machine.debug_info")) as string;
    }

    public async gcode(command: string): Promise<string> {
        return (await this.connection.call("machine.gcode", [
            command,
        ])) as string;
    }

    public async home(
        axes: { x?: boolean; y?: boolean; z?: boolean } = {},
    ): Promise<void> {
        return (await this.connection.call("machine.home", axes)) as void;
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
        return (await this.connection.call("machine.move", axes)) as void;
    }

    public async finishMoves(): Promise<void> {
        return (await this.connection.call("machine.finish_moves")) as void;
    }

    public async position(): Promise<PositionReport> {
        return (await this.connection.call(
            "machine.position",
        )) as PositionReport;
    }

    public async enableMovement(): Promise<void> {
        return (await this.connection.call("machine.enable_movement")) as void;
    }

    public async disableMovement(): Promise<void> {
        return (await this.connection.call("machine.disable_movement")) as void;
    }

    public async enableLight(
        which: string,
        color: [number, number, number] = [255, 255, 255],
    ): Promise<void> {
        return (await this.connection.call("machine.enable_light", {
            which,
            color,
        })) as void;
    }

    public async disableLight(which: string): Promise<void> {
        return (await this.connection.call("machine.disable_light", {
            which,
        })) as void;
    }

    public async enablePump(which: string): Promise<void> {
        return (await this.connection.call("machine.enable_pump", {
            which,
        })) as void;
    }

    public async disablePump(which: string): Promise<void> {
        return (await this.connection.call("machine.disable_pump", {
            which,
        })) as void;
    }

    public async enableValve(which: string): Promise<void> {
        return (await this.connection.call("machine.enable_valve", {
            which,
        })) as void;
    }

    public async disableValve(which: string): Promise<void> {
        return (await this.connection.call("machine.disable_valve", {
            which,
        })) as void;
    }

    public async pressure(which: string): Promise<number> {
        return (await this.connection.call("machine.pressure", {
            which,
        })) as number;
    }
}

export interface MachineStatus {
    readonly connected: boolean;
    readonly port?: string;
    readonly controller?: ControllerState;
}

export interface ControllerState {
    readonly axes: Record<string, AxisState>;
    readonly firmware_info: string;
    readonly debug_info: string;
    readonly movement_enabled: boolean;
    readonly pumps: Record<string, boolean>;
    readonly valves: Record<string, boolean>;
    readonly lights: Record<string, false | [number, number, number]>;
    readonly pressure: Record<string, number>;
}

export interface AxisState {
    readonly position: string;
    readonly reported_position: string;
    readonly kind: "linear" | "rotational";
    readonly homed: boolean;
}

export type PositionReport = Record<string, number>;
