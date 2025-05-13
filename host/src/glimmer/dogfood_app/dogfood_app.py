# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


class DogfoodApp:
    def load_settings(self):
        pass

    def connect_to_machine(self):
        """Connect to the machine and cameras."""
        pass

    def setup_machine(self):
        """Run mechanical and visual homing."""
        pass

    def load_job_config(self):
        pass

    def get_job_config(self):
        pass

    def set_job_config_board_enabled(self, *, board_name: str, enabled: bool):
        pass

    def set_job_config_board_placement_enabled(self, *, board_name: str, placement_reference: str, enabled: bool):
        pass

    def load_feeders_config(self):
        pass

    def get_feeders_config(self):
        pass

    def set_feeders_config_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        pass

    def set_feeders_config_feeder_part(self, *, feeder_name: str, part_name: str):
        pass

    def start_preflight_workflow(self):
        pass

    def get_preflight_workflow_state(self):
        pass

    def handle_preflight_workflow_event(self, *, event: str):
        pass

    def jog_head(self):
        pass

    def jog_left_nozzle(self):
        pass

    def jog_right_nozzle(self):
        pass

    def start_job(self):
        pass

    def get_job_state(self):
        pass
