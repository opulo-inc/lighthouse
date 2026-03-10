export type * from "@glimmer/schema/glimmer.dogfood.app.preflight.review.rpc";

import type { Feeder, Fiducial, Placement } from "@glimmer/schema/glimmer.dogfood.app.preflight.review.rpc";

export type ViewableItem = "visual_home" | "bottom_camera" | Feeder | Fiducial | Placement;
