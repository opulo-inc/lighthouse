/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html, type TemplateResult } from "lit";
import { Disposables } from "../../../base/disposable";
import { ConnectionStub, type Request } from "../../../base/jsonrpc";
import type { Glimmer } from "../../../core/glimmer";
import "../app/connecting-to-host";
import "../console-output/console-output";
import "../debug/debug-rpc";
import "../debug/debug-show-object";
import "../icon/icon";

export interface GalleryEntry {
    disposables?: Disposables;
    setup?(glimmer: Glimmer): void;
    teardown?(glimmer: Glimmer): void;
    render(): TemplateResult;
}

export const galleryDefs: Record<string, Record<string, GalleryEntry>> = {
    "<gl-connecting-to-host>": {
        connecting: {
            setup(glimmer) {
                glimmer.setState({
                    connection: {
                        state: "connecting",
                    },
                });
            },
            render() {
                return html`<gl-connecting-to-host></gl-connecting-to-host>`;
            },
        },
        error: {
            setup(glimmer) {
                glimmer.setState({
                    connection: {
                        state: "closed",
                    },
                });
            },
            render() {
                return html`<gl-connecting-to-host></gl-connecting-to-host>`;
            },
        },
    },
    "<gl-console-output>": {
        example: {
            render() {
                return html`<gl-console-output>Hello, world!</gl-console-output>`;
            },
        },
        scroll: {
            render() {
                return html`<gl-console-output>${fillerText.split(". ").join("\n").repeat(10)}</gl-console-output>`;
            },
        },
    },
    "<gl-debug-rpc>": {
        example: {
            setup(glimmer) {
                const conn = glimmer.rpc.connection as ConnectionStub;
                this.disposables?.add(
                    glimmer.rpc.connection.onRequestSend((r: Request) => {
                        conn.reply(
                            r.method == "example"
                                ? {
                                      id: r.id ?? 0,
                                      method: r.method ?? "",
                                      result: r.params,
                                  }
                                : {
                                      id: r.id ?? 0,
                                      method: r.method ?? "",
                                      error: {
                                          code: -32600,
                                          message: "Invalid request example!",
                                      },
                                  },
                        );

                        conn.notify({
                            method: "event.heartbeat",
                            params: { ts: 1234 },
                        });
                    }),
                );
                window.setTimeout(() => {
                    void conn.call("example", [1, 2, 3]);
                    void conn.call("causes error", { oh: "no" }).catch(() => {});
                }, 100);
            },
            teardown() {},
            render() {
                return html`<gl-debug-rpc></gl-debug-rpc>`;
            },
        },
    },
    "<gl-debug-show-object>": {
        example: {
            setup(glimmer) {},
            render() {
                return html`<gl-debug-show-object
                    .object=${{
                        key: "value",
                        color: "blue",
                        options: { size: "large", volume: 123.45234, count: 3, "can-we-nest-more": { well: "yes!" } },
                        3: "keys can be numbers",
                    }}></gl-debug-show-object>`;
            },
        },
    },
    "<gl-icon>": {
        examples: {
            render() {
                return html`
                    <p>Emphasis</p>
                    <div style="font-size: 4rem;">
                        <gl-icon emphasis="low">home</gl-icon>
                        <gl-icon>home</gl-icon>
                        <gl-icon emphasis="high">home</gl-icon>
                    </div>
                    <p>Optical size</p>
                    <div style="font-size: 4rem;">
                        <gl-icon optical-size="s">home</gl-icon>
                        <gl-icon optical-size="m">home</gl-icon>
                        <gl-icon optical-size="l">home</gl-icon>
                        <gl-icon optical-size="xl">home</gl-icon>
                    </div>
                    <p>Fill</p>
                    <div style="font-size: 4rem;">
                        <gl-icon>home</gl-icon>
                        <gl-icon fill>home</gl-icon>
                    </div>
                `;
            },
        },
    },
};

const fillerText =
    "You are a worm through time. The thunder song distorts you. Happiness comes. White pearls, but yellow and red in the eye. Through a mirror, inverted is made right. Leave your insides by the door. Push the fingers through the surface into the wet. You've always been the new you. You want this to be true. We stand around you while you dream. You can almost hear our words but you forget. This happens more and more now. You gave us the permission in your regulations. We wait in the stains. The word that describes this is redacted. Repeat the word. The name of the sound. It resonates in your house. After the song, time for applause. We build you till nothing remains. The egg cracks and the truth will emerge out of you. You are home. You remind us of home. You've taken your boss with your boss with you. All hair must be eaten. Under the conceptual reality behind this reality you must want these waves to drag you away. After the song, time for applause. This cliché is death out of time, breaking the first the second the third the fourth wall, the fifth wall, floor; no floor: you fall!";
