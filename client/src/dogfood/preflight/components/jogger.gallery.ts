/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { create, watch } from "@glimmer/common/yrsa";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { GlimmerElement } from "@glimmer/elements";
import type { GalleryEntries } from "@glimmer/gallery";
import { customElement, html } from "@glimmer/lit";
import "./jogger";
import type { XYR } from "./jogger";

const joggerDemoStore = create(() => {
    return {
        xy: [1, 2],
        xyz: [1, 2, 3],
        xyr: [[1, 2], 90],
    };
});

const adjustPositionXY = async (xy: Vec2) => {
    await wait(1000);
    joggerDemoStore.set({ xy });
};

const adjustPositionXYZ = async (xyz: Vec3) => {
    await wait(1000);
    joggerDemoStore.set({ xyz });
};

const adjustPositionXYR = async (xyr: XYR) => {
    await wait(1000);
    joggerDemoStore.set({ xyr });
};

@customElement("gallery-jogger-demo")
/* @ts-expect-error: this class is used below */
class _JoggerDemo extends GlimmerElement {
    @watch(joggerDemoStore.leaves.xy)
    accessor position_xy!: Vec2;

    @watch(joggerDemoStore.leaves.xyz)
    accessor position_xyz!: Vec3;

    @watch(joggerDemoStore.leaves.xyr)
    accessor position_xyr!: XYR;

    protected override render(): unknown {
        const { position_xy, position_xyr, position_xyz } = this;

        return html`<gl-stack>
            <df-jogger-xy name="XY" .position=${position_xy} .adjustPosition=${adjustPositionXY}></df-jogger-xy>
            <df-jogger-xyz name="XYZ" .position=${position_xyz} .adjustPosition=${adjustPositionXYZ}></df-jogger-xyz>
            <df-jogger-dxyr name="DXYR" .position=${position_xyr} .adjustPosition=${adjustPositionXYR}></df-jogger-dxyr>
        </gl-stack>`;
    }
}

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gallery-jogger-demo></gallery-jogger-demo>
                <gl-button @--button-click=${() => joggerDemoStore.set(joggerDemoStore.getInitial())}>
                    Reset positions
                </gl-button>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
