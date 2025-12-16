# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import ReviewService


@dataclass(kw_only=True)
class ReviewActivity(BaseActivity):
    service: ReviewService

    @property
    @override
    def state(self) -> s.Review:
        return s.Review.from_model(self.service.review)

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @override
    def on_start(self):
        self.service.start()

    @action
    def move_to_park(self):
        self.service.move_to_park()

    @action
    def view_item(self, item: s.ViewableItemKey, view: s.ItemView):
        self.service.view_item(item, view)

    @action
    def confirm(self):
        self.service.confirm()
        self.context.pop_activity(value="confirmed")

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
