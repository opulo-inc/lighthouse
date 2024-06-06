# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from decimal import Decimal

from rich import print

from .board import Board, BoardDefn, BoardFiducial, BoardFiducialDefn, BoardPart, BoardPartDefn
from .dimensions import SidedLocation2D
from .parts import FiducialDefn, PartDefn
from .project import Project
from .registry import Ref, Registry
from .scripts import ScriptDefn

# -----


def make_example_project():
    reg = Registry()
    reg.activate()

    pos_file_contents = """
    C1        100u        CP_Elec_8x10.5                  29.9250    -8.4000    0.0000  bottom  8x10  UUD1V101MNL1GS
    C2        10u         C_1206_HandSolder               46.5041   -18.4525  -90.0000  bottom  1206 GRM21BR61E106KA73L
    C3        10u         C_0805_HandSolder               40.5041   -18.4525  -90.0000  bottom  0805 GRM21BR61E106XXXXX
    C8        100n        C_0805_HandSolder               21.9733   -30.3900  -90.0000  bottom  0805 CL21B104KBCNNNC
    C9        4u7         C_0805_HandSolder               24.4733   -30.3900   90.0000  bottom  0805 CL21A475KAQNNNE
    C10       100p        C_0805_HandSolder               29.4733   -30.3900   90.0000  bottom  0805 CC0805JRNPO9BN101
    C11       100n        C_0805_HandSolder               46.4733   -30.3900   90.0000  bottom  0805 CL21A105KBCLNNC
    C14       1u          C_0805_HandSolder               49.0000   -30.3900  -90.0000  bottom  0805 CL21A105KBCLNNC
    D1        1N5817      D_SOD-123+SOD-123F              29.9250    -1.9000    0.0000  bottom  SOD-123  B5819W
    D2        1N5817      D_SOD-123+SOD-123F              43.5041   -18.4525   90.0000  bottom  SOD-123  B5819W
    R1        10M         R_0805_HandSolder               14.4733   -30.3900   90.0000  bottom  0805  RC0805JR-0710ML
    R2        10M         R_0805_HandSolder               16.9733   -30.3900   90.0000  bottom  0805  RC0805JR-0710ML
    R4        200k        R_0805_HandSolder               26.9733   -30.3900  -90.0000  bottom  0805  RT0805DRD07200KL
    R5        20k         R_0805_HandSolder               31.9733   -30.3900   90.0000  bottom  0805  RT0805FRE0720KL
    R6        10R         R_0805_HandSolder               51.5000   -30.3900  -90.0000  bottom  0805  RT0805FRE0710RL
    R7        10M         R_0805_HandSolder               54.0000   -30.3900   90.0000  bottom  0805  RC0805JR-0710ML
    R8        4k7         R_0805_HandSolder               25.8000   -25.2000   90.0000  bottom  0805  RT0805FRE074K7L
    U1        TC1044SxOA  SOIC-8_3.9x4.9mm_P1.27mm        28.5041   -18.8125  180.0000  bottom  SOIC-8  TC1044SEOA713
    U2        NJM2068     SOIC-8+DMP-8_5mmx5mm_P1.27mm    40.4733   -30.1400  180.0000  bottom  SOIC-8  NJM2068M
    FID1      Fiducial    Fiducial_1mm_Mask3mm            50.0000   -25.0000    0.0000  bottom  1x3  N/A"""

    default_part_script_def = ScriptDefn(name="default_part.py", code="...")
    default_fiducial_script_def = ScriptDefn(name="default_fiducial.py", code="...")

    fiducial_defs: dict[str, FiducialDefn] = {}
    part_defs: dict[str, PartDefn] = {}
    part_placement_defs = []
    fiducial_location_defs = []

    for line in pos_file_contents.splitlines():
        if not line:
            continue

        ref, val, package, x, y, rot, side, short_package, mpn = line.split()

        def_name = f"{ref[:1]}-{val}-{short_package}"

        location = SidedLocation2D(
            x=Decimal(x),
            y=Decimal(y),
            rotation=Decimal(rot),
            side="front" if side in ("front", "top") else "back",
        )

        if ref.startswith("FID"):
            if def_name not in fiducial_defs:
                fiducial_defs[def_name] = FiducialDefn(
                    name=def_name,
                    top_vision_script=Ref(default_fiducial_script_def),
                )

            fiducial_def = fiducial_defs[def_name]

            fiducial_location_defs.append(
                BoardFiducialDefn(
                    reference=ref,
                    value=val,
                    package=package,
                    fiducial=Ref(fiducial_def),
                    location=location,
                )
            )

        else:
            if def_name not in part_defs:
                part_defs[def_name] = PartDefn(
                    name=def_name,
                    description=val,
                    part_no=mpn,
                    package=package,
                    bottom_vision_script=Ref(default_part_script_def),
                )

            part_def = part_defs[def_name]

            part_placement_defs.append(
                BoardPartDefn(
                    reference=ref,
                    value=val,
                    package=package,
                    part=Ref(part_def),
                    location=location,
                )
            )

    board_def = BoardDefn(
        name="Coupling Constant",
        part_defns={x.ulid: x for x in part_placement_defs},
        fiducial_defns={x.ulid: x for x in fiducial_location_defs},
    )

    project = Project(
        script_defns={x.ulid: x for x in [default_part_script_def, default_fiducial_script_def]},
        part_defns={x.ulid: x for x in part_defs.values()},
        fiducial_defns={x.ulid: x for x in fiducial_defs.values()},
        board_defns={x.ulid: x for x in [board_def]},
        boards={
            x.ulid: x
            for x in [
                Board(
                    defn=Ref(board_def),
                    location=SidedLocation2D(
                        x=Decimal(20),
                        y=Decimal(20),
                        rotation=Decimal(90),
                        side="back",
                    ),
                    parts=[BoardPart(defn=p) for p in part_placement_defs],
                    fiducials=[BoardFiducial(defn=Ref(f)) for f in fiducial_location_defs],
                ),
                Board(
                    defn=Ref(board_def),
                    location=SidedLocation2D(
                        x=Decimal(100),
                        y=Decimal(20),
                        rotation=Decimal(90),
                        side="back",
                    ),
                    parts=[BoardPart(defn=Ref(p)) for p in part_placement_defs],
                    fiducials=[BoardFiducial(defn=Ref(f)) for f in fiducial_location_defs],
                    enabled=False,
                ),
            ]
        },
    )

    return reg, project


if __name__ == "__main__":
    reg, project = make_example_project()
    print(project.part_defns)
    # print(project_file.model_dump_json(indent=2))
