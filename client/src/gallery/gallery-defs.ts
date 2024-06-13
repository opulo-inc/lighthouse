/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import activityBarGallery from "@glimmer/elements/activity-bar/activity-bar.gallery";
import badgeGallery from "@glimmer/elements/badge/badge.gallery";
import buttonGallery from "@glimmer/elements/button/button.gallery";
import comboboxGallery from "@glimmer/elements/combobox/combobox.gallery";
import consoleOutputGallery from "@glimmer/elements/console-output/console-output.gallery";
import copyToClipboardGallery from "@glimmer/elements/copy-to-clipboard/copy-to-clipboard.gallery";
import dynamicTabsGallery from "@glimmer/elements/dynamic-tabs/dynamic-tabs.gallery";
import iconGallery from "@glimmer/elements/icon/icon.gallery";
import layoutGallery from "@glimmer/elements/layout/layout.gallery";
import menuGallery from "@glimmer/elements/menu/menu.gallery";
import messageGallery from "@glimmer/elements/message/message.gallery";
import miniscrollGallery from "@glimmer/elements/miniscroll/miniscroll.gallery";
import panelGallery from "@glimmer/elements/panel/panel.gallery";
import shoelaceGallery from "@glimmer/elements/shoelace/shoelace.gallery";
import sidenavGallery from "@glimmer/elements/sidenav/sidenav.gallery";
import statusBarGallery from "@glimmer/elements/status-bar/status-bar.gallery";
import textFieldGallery from "@glimmer/elements/text-field/text-field.gallery";
import titleBarGallery from "@glimmer/elements/title-bar/title-bar.gallery";
import connectingToHostGallery from "@glimmer/ui/components/connecting-to-host/connecting-to-host.gallery";
import debugRpcGallery from "@glimmer/ui/components/debug/debug-rpc.gallery";
import debugShowObjectGallery from "@glimmer/ui/components/debug/debug-show-object.gallery";
import feederControlFeederGallery from "@glimmer/ui/components/feeder-control/feeder-control-feeder.gallery";
import feederControlFeedersGallery from "@glimmer/ui/components/feeder-control/feeder-control-feeders.gallery";
import feederControlFloorProgrammerGallery from "@glimmer/ui/components/feeder-control/feeder-control-floor-programmer.gallery";
import gcodeConsoleGallery from "@glimmer/ui/components/gcode-console/gcode-console.gallery";
import machineControlAxesGallery from "@glimmer/ui/components/machine-control/machine-control-axes.gallery";
import machineControlConnectionGallery from "@glimmer/ui/components/machine-control/machine-control-connection.gallery";
import machineControlLightsGallery from "@glimmer/ui/components/machine-control/machine-control-lights.gallery";
import machineControlPneumaticsGallery from "@glimmer/ui/components/machine-control/machine-control-pneumatics.gallery";
import shellGallery from "@glimmer/ui/components/shell/shell.gallery";
import designTokensGallery from "@glimmer/ui/design-tokens/design-tokens.gallery";
import formGallery from "@glimmer/ui/internals/form.gallery";
import type { GalleryEntry } from "./types";

type GalleryEntries = Record<string, GalleryEntry>;
type GalleryGroup = Record<string, GalleryEntries>;

export const galleryDefs: Record<string, GalleryGroup> = {
    Meta: {
        "design-tokens": designTokensGallery,
        forms: formGallery,
        layout: layoutGallery,
        shoelace: shoelaceGallery,
    },
    Elements: {
        "gl-activity-bar": activityBarGallery,
        "gl-badge": badgeGallery,
        "gl-button": buttonGallery,
        "gl-combobox": comboboxGallery,
        "gl-copy-to-clipboard": copyToClipboardGallery,
        "gl-dynamic-tabs": dynamicTabsGallery,
        "gl-icon": iconGallery,
        "gl-menu": menuGallery,
        "gl-message": messageGallery,
        "gl-miniscroll": miniscrollGallery,
        "gl-panel": panelGallery,
        "gl-sidenav": sidenavGallery,
        "gl-status-bar": statusBarGallery,
        "gl-text-field": textFieldGallery,
        "gl-title-bar": titleBarGallery,
    },
    Components: {
        "gl-connecting-to-host": connectingToHostGallery,
        "gl-console-output": consoleOutputGallery,
        "gl-debug-rpc": debugRpcGallery,
        "gl-debug-show-object": debugShowObjectGallery,
        "gl-feeder-control-feeder": feederControlFeederGallery,
        "gl-feeder-control-feeders": feederControlFeedersGallery,
        "gl-feeder-control-floor-programmer": feederControlFloorProgrammerGallery,
        "gl-gcode-console": gcodeConsoleGallery,
        "gl-machine-control-axes": machineControlAxesGallery,
        "gl-machine-control-connection": machineControlConnectionGallery,
        "gl-machine-control-lights": machineControlLightsGallery,
        "gl-machine-control-pneumatics": machineControlPneumaticsGallery,
        "gl-shell": shellGallery,
    },
};
