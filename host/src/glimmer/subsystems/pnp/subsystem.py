# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.fura import IServiceContext


def setup_subsystem(context: IServiceContext):
    subsystem = PickAndPlaceService(context)

    context.register_command("pnp.calibrate", lambda: None)
    context.register_command("pnp.move", lambda: None)
    context.register_command("pnp.measure", lambda: None)
    context.register_command("pnp.feed", lambda: None)
    context.register_command("pnp.pick", lambda: None)
    context.register_command("pnp.place", lambda: None)
    context.register_command("pnp.discard", lambda: None)
    context.register_command("pnp.change_nozzle", lambda: None)


class PickAndPlaceService:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context

    def calibrate(self):
        pass

    def move(self):
        pass

    def measure(self):
        pass

    def feed(self):
        pass

    def pick(self):
        pass

    def place(self):
        pass

    def discard(self):
        pass

    def change_nozzle(self):
        pass
