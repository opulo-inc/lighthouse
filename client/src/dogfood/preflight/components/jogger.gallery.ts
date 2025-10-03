/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { emptyJoggerXY, emptyJoggerXYR, emptyJoggerXYZ, type Jogger } from "../common/jogger";
import "./jogger";

export default {
    default: {
        render() {
            const makeAdjustPosition = (jogger: Jogger) => {
                return async (position: (typeof jogger)["position"]) => {
                    jogger.is_moving = true;
                    jogger.target = position;
                    await new Promise<void>((resolve) => {
                        window.setTimeout(() => {
                            jogger.position = position;
                            jogger.is_moving = false;
                            resolve();
                        }, 500);
                    });
                };
            };

            const joggerXY = emptyJoggerXY();
            const adjustPositionXY = makeAdjustPosition(joggerXY);
            const joggerXYZ = emptyJoggerXYZ();
            const adjustPositionXYZ = makeAdjustPosition(joggerXYZ);
            const joggerXYR = emptyJoggerXYR();
            const adjustPositionXYR = makeAdjustPosition(joggerXYR);

            return html`<gl-stack>
                <df-jogger-xy name="XY" .jogger=${joggerXY} .adjustPosition=${adjustPositionXY}></df-jogger-xy>
                <df-jogger-xyz name="XYZ" .jogger=${joggerXYZ} .adjustPosition=${adjustPositionXYZ}></df-jogger-xyz>
                <df-jogger-xyr name="XYR" .jogger=${joggerXYR} .adjustPosition=${adjustPositionXYR}></df-jogger-xyr>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
