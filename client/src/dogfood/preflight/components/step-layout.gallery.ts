/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html, nothing } from "@glimmer/lit";

import { emptyJoggerXY } from "../common/jogger";
import "./step-layout";

const placeholderText = `A fictional poet once said "Beyond the shadow you settle for, there is a miracle, illuminated." I will not settle for a shadow. I will find the miracle, through the night. It's not just victims and monsters; I see now, there are heroes as well. We can find our way through the darkness. We will break through the surface and crash into the light. - Alan Wake`;

export default {
    empty: {
        render() {
            return html`<df-step-layout></df-step-layout>`;
        },
    },
    basic: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    multipleText: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    textAndImage: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <img src="/static/images/v4-ortho-hero.webp" style="background-color: var(--color-purple-50);" />
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    textAndControls: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <df-jogger-xy .jogger=${emptyJoggerXY()}></df-jogger-xy>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    textAndSidebar: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <p slot="sidebar">${placeholderText}</p>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    textAndSidebarPanels: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <gl-panel slot="sidebar" title="Panel 1"> ${placeholderText} </gl-panel>
                <gl-panel slot="sidebar" title="Panel 2"> ${placeholderText} </gl-panel>
                <df-jogger-xy slot="sidebar" .jogger=${emptyJoggerXY()}></df-jogger-xy>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    kitchenSink: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <df-cameras slot="camera"></df-cameras>
                <gl-panel slot="sidebar" title="Panel 1"> ${placeholderText} </gl-panel>
                <gl-panel slot="sidebar" title="Panel 2"> ${placeholderText} </gl-panel>
                <df-jogger-xy slot="sidebar" .jogger=${emptyJoggerXY()}></df-jogger-xy>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    scrolling: {
        render() {
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <div style="overflow-x: scroll; width: 100%; border: 2px solid orange">
                    <div style="display: block; color: red; width: 2000px; height: 100px;">${placeholderText}</div>
                </div>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <p>${placeholderText}</p>
                <df-cameras slot="camera"></df-cameras>
                <gl-panel slot="sidebar" title="Panel 1"> ${placeholderText} </gl-panel>
                <gl-panel slot="sidebar" title="Panel 2"> ${placeholderText} </gl-panel>
                <df-jogger-xy slot="sidebar" .jogger=${emptyJoggerXY()}></df-jogger-xy>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button slot="right">Right!</gl-button>
            </df-step-layout>`;
        },
    },
    dynamicSidebar: {
        render({ host }) {
            const sidebar = showSidebar
                ? html` <gl-panel slot="sidebar" title="Panel 1"> ${placeholderText} </gl-panel>
                      <gl-panel slot="sidebar" title="Panel 2"> ${placeholderText} </gl-panel>`
                : nothing;
            return html`<df-step-layout title="Example" icon="developer_board">
                <p>${placeholderText}</p>
                ${sidebar}
                <df-cameras slot="camera"></df-cameras>
                <gl-button slot="left" variant="ghost">Left!</gl-button>
                <gl-button
                    slot="right"
                    @--button-click=${() => {
                        showSidebar = !showSidebar;
                        host.requestUpdate();
                    }}>
                    Toggle Sidebar
                </gl-button>
            </df-step-layout>`;
        },
    },
} satisfies GalleryEntries;

let showSidebar = false;
