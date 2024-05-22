/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import designTokensGallery from "../../design-tokens/design-tokens.gallery";
import formGallery from "../../internals/form.gallery";
import buttonGallery from "../button/button.gallery";
import connectingToHostGallery from "../connecting-to-host/connecting-to-host.gallery";
import consoleOutputGallery from "../console-output/console-output.gallery";
import debugRpcGallery from "../debug/debug-rpc.gallery";
import debugShowObjectGallery from "../debug/debug-show-object.gallery";
import feederControlFeederGallery from "../feeder-control/feeder-control-feeder.gallery";
import feederControlFeedersGallery from "../feeder-control/feeder-control-feeders.gallery";
import feederControlFloorProgrammerGallery from "../feeder-control/feeder-control-floor-programmer.gallery";
import gcodeConsoleGallery from "../gcode-console/gcode-console.gallery";
import iconGallery from "../icon/icon.gallery";
import layoutGallery from "../layout/layout.gallery";
import machineControlAxesGallery from "../machine-control/machine-control-axes.gallery";
import machineControlConnectionGallery from "../machine-control/machine-control-connection.gallery";
import machineControlLightsGallery from "../machine-control/machine-control-lights.gallery";
import machineControlPneumaticsGallery from "../machine-control/machine-control-pneumatics.gallery";
import menuGallery from "../menu/menu.gallery";
import shoelaceGallery from "../shoelace/shoelace.gallery";
import sidenavGallery from "../sidenav/sidenav.gallery";
import textInputGallery from "../text-input/text-input.gallery";
import type { GalleryEntry } from "./types";

export const galleryDefs: Record<string, Record<string, GalleryEntry>> = {
    "design-tokens": designTokensGallery,
    layout: layoutGallery,
    forms: formGallery,
    shoelace: shoelaceGallery,
    "gl-button": buttonGallery,
    "gl-connecting-to-host": connectingToHostGallery,
    "gl-console-output": consoleOutputGallery,
    "gl-debug-rpc": debugRpcGallery,
    "gl-debug-show-object": debugShowObjectGallery,
    "gl-feeder-control-feeder": feederControlFeederGallery,
    "gl-feeder-control-feeders": feederControlFeedersGallery,
    "gl-feeder-control-floor-programmer": feederControlFloorProgrammerGallery,
    "gl-gcode-console": gcodeConsoleGallery,
    "gl-icon": iconGallery,
    "gl-machine-control-axes": machineControlAxesGallery,
    "gl-machine-control-connection": machineControlConnectionGallery,
    "gl-machine-control-lights": machineControlLightsGallery,
    "gl-machine-control-pneumatics": machineControlPneumaticsGallery,
    "gl-menu": menuGallery,
    "gl-sidenav": sidenavGallery,
    "gl-text-input": textInputGallery,
};
