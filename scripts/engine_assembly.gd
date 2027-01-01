extends Node3D

## An engine built up from its parts as the active car has them: the long block with
## its front drive (balancer, timing tab, pulleys, belt), the camshaft, the intake, its carburetors, the
## distributor, the air cleaner, and the plug wires. Each part is a rig under `frame`,
## keyed by `GameState.HOOD_ENGINE`, a hood slot, or `WIRES`, so the hood screen can lift
## it out on its own. Parts are built in engine units: +X toward the back of the car, +Y
## to the car's right, +Z up, the crank at Z -0.36 and the block 3 long. `frame` turns
## them into meters, standing up in the Y-up world.

## Engine models are built about four and a half times real size.
const ENGINE_SCALE := 0.22
const CRANK_Z := -0.36
const WIRES := "wires"
## The belt and what it drives off the front of the engine, which pull off like the wires.
const FRONT := "front"

## Where the cast-iron intake's carburetor pad is, and the distributor's base on any intake.
## The engine models carry their stock intake, carburetor and distributor at these spots.
const IRON_PAD := Vector3(0.0, 0.0, 1.08)
const DISTRIBUTOR_BASE := Vector3(0.92, 0.0, 1.05)
## The cap's plug towers stand in a ring this wide, their tops this high off the base.
const CAP_TOWER_R := 0.12
const CAP_TOWER_TOP := 0.42
## Cylinder centers along the block, front to back.
const BORES_X: Array[float] = [-1.05, -0.355, 0.355, 1.05]
## Spark plugs stand out of the heads' outer faces, this far out and this high.
const PLUG_Y := 0.86
const PLUG_Z := 0.72
## Plug wires run up over the valve covers here and down the outside of the heads here,
## as (out from the middle, height).
const WIRE_OVER := Vector2(0.72, 1.42)
const WIRE_BEND := Vector2(1.08, 1.36)
const WIRE_DOWN := Vector2(1.04, 0.95)
## Ports on the heads' top faces that a runner intake bolts to, out from the middle.
const PORT_Y := 0.36
const PORT_Z := 1.18
## The bottom of an aftermarket intake's plenum, down in the valley.
const INTAKE_FLOOR := 0.9
const INTAKE_WIDTH := 0.5
## Ends of the intake where it bolts down, one each side.
const INTAKE_BOLTS: Array[Vector3] = [Vector3(-0.74, 0.2, 1.08), Vector3(0.74, -0.2, 1.08)]
## Engine mounts: an ear off each front corner of the block beside the timing cover, the
## bolt standing up through it.
const MOUNT_BOLTS: Array[Vector3] = [Vector3(-1.58, 0.53, 0.1), Vector3(-1.58, -0.53, 0.1)]
## Head bolts, front and back on each head's sloping inner top face, below the valve
## cover, square to that face. The face runs from `HEAD_DECK_IN` (out from the middle,
## height) up to `HEAD_DECK_OUT`. The right head (+Y) first.
const HEAD_BOLT_X := 1.26
const HEAD_BOLT_Y := 0.3
const HEAD_DECK_IN := Vector2(0.09, 0.79)
const HEAD_DECK_OUT := Vector2(0.59, 1.18)
## The camshaft lies down the valley on top of the block, running back into the
## distributor's boss, where the heads close in over it. A retainer plate holds its front
## end, with a bolt each side.
const CAM_Z := 0.8
const CAM_FRONT_X := -1.42
const CAM_BACK_X := 1.0
const CAM_BOLTS: Array[Vector3] = [Vector3(-1.32, 0.12, 0.765), Vector3(-1.32, -0.12, 0.765)]
## The distributor's hold-down clamp bolt, on the boss behind it.
const CLAMP_BOLT := Vector3(1.16, 0.0, 1.05)

## The front drive. The timing cover's face is at `COVER_X`; pulleys line up on `BELT_X`.
const COVER_X := -1.67
const BELT_X := -2.02
const BALANCER_R := 0.38
## How far the belt stands out of the crank pulley's groove at most, and the radius the
## timing mark's line has to be seen from, out to the rim.
const BELT_OVER := 0.06
const MARK_SEEN_R := 0.31
const PUMP_CENTER := Vector2(0.0, 0.32)
const ALTERNATOR_CENTER := Vector2(0.95, 0.45)
## The timing tab: its 0 mark this far clockwise from the top as seen from the front,
## and each degree of timing drawn this many degrees of arc so the marks can be read.
const TAB_ZERO_DEG := 165.0
const TAB_ARC_PER_DEG := 3.0
const TAB_BTDC_MAX := 20
const TAB_ATDC_MAX := 4

## The Ford flathead, laid out as tools/make_flathead.py builds its model: measurements
## in inches there, from the crank, +X back, +Y right, +Z up; `fh()` turns them into
## engine units. Its model carries the whole engine, and its own front drive (timing
## cover, water pumps, generator, fan, belt) stays with the long block; the balancer and
## the timing tab are built here on its crank, ahead of the belt.
const FH_FAMILY := "ford-flathead"
const FH_IN := 0.0254 / ENGINE_SCALE
const FH_DECK := 10.45
const FH_DECK_OUT := 2.6
const FH_HEAD_INNER := 8.6
const FH_BANK_SHIFT := 0.5
const FH_BORES_X: Array[float] = [-6.375, -2.125, 2.125, 6.375]
const FH_PLUG_X: Array[float] = [-8.3, -2.8, 2.8, 8.3]
const FH_PLUG_IN := 3.15
## Height off the deck of the top the head bolts go into, and of the plugs' seats, by
## the heads' finish.
const FH_HEAD_TOP := {"": 1.9, "finned": 2.0}
const FH_PLUG_SEAT := {"": 1.9, "finned": 1.4}
const FH_HEAD_BOLT_X := 9.0
const FH_HEAD_BOLT_IN := 4.25
const FH_COVER_X := -12.5
const FH_BELT_X := -13.6
const FH_PULLEY_R := 3.2
## Middle of the distributor cap's face, lying forward off the cam's nose.
const FH_CAP := Vector3(-14.6, 1.8, 5.2)
const FH_CAP_R := 1.8
const FH_DIST_BOLT := Vector3(-12.5, 3.5, 5.2)
const FH_MOUNTS: Array[Vector3] = [Vector3(-11.5, 6.9, 0.0), Vector3(-11.5, -6.9, 0.0)]
## The camshaft lies on the valley floor once the intake and heads are off.
const FH_CAM := Vector3(-9.5, 9.5, 11.0)
const FH_INTAKE_TOP := 12.0
const FH_INTAKE_BOLTS: Array[Vector3] = [Vector3(-8.5, 2.92, 12.0), Vector3(8.5, -2.92, 12.0)]
## Under the car: each exhaust style's outlets, the right bank's and the left's, and how far
## along the block and how high the stock logs run, from their middle.
const FH_OUTLETS := {
	"log": [Vector3(-10.0, 9.04, 0.45), Vector3(-9.0, -9.04, 0.45)],
	"cast": [Vector3(8.55, 11.88, -0.28), Vector3(6.5, -9.4, -2.9)],
	"lakes": [Vector3(11.1, 14.93, -5.1), Vector3(12.1, -14.93, -5.1)],
	"center-dump": [Vector3(-0.1, 10.6, -1.9), Vector3(0.9, -10.6, -1.9)],
}
const FH_EXHAUST_RUN := Vector3(9.6, 9.04, 3.95)
## Plug wires run along the heads' inner edges, this far in from the outer edge and up.
const FH_WIRE_A := 8.0
const FH_WIRE_H := 2.5
## Model nodes that are not the long block's: they are other parts' rigs, or the crank
## pulley the balancer stands in for.
const _FH_NODES_OFF_BLOCK: Array[String] = ["exhaust", "cylinder_head", "spark_plug", "water_outlet", "plug_conduit", "intake_manifold", "carburetor", "carb_throat", "distributor", "pulley_crank", "crank_snout", "belt", "generator", "pulley_generator", "pulley_pump", "fan_"]
## The flathead's front drive in its model: belt, generator, fan, and the pulleys the belt
## turns. The water pump housings stay on the block.
const _FH_NODES_FRONT: Array[String] = ["belt", "generator", "pulley_generator", "pulley_pump", "fan_"]
const _FH_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "water_outlet", "plug_conduit"]

## The small-blocks, each drawn from its own model with the stock parts on it: the iron
## intake with its thermostat housing, the four-barrel, the 14 inch air cleaner, the
## distributor, the coil, the plugs and the cast-iron exhaust manifolds; headers and the
## aluminum speed parts are models of their own. The balancer and the timing tab are
## built here on the crank. A `SmallBlock` holds where things are on one model, in inches
## from the crank as the flathead's are (`fh()` turning them into engine units).
##
## The Chevy, laid out as tools/make_sbc.py builds its model.
const SB_FAMILY := "chevy-sbc"
const SB_MODEL := "res://assets/parts/engine-sbc-350.glb"
const SB_BORE_MID := -0.49
const SB_BANK_SHIFT := 0.425
const SB_BORES_X: Array[float] = [-6.6, -2.2, 2.2, 6.6]
## The block's back face, where the transmission's bell housing bolts on.
const SB_BLOCK_BACK := 10.6
## The carb pad's top, the carburetor's top where the air cleaner sits, and the stock
## cleaner's wing nut top and radius.
const SB_PAD := Vector3(-0.45, 0.0, 13.55)
const SB_CARB_TOP := 16.7
const SB_WINGNUT_TOP := 21.1
const SB_CLEANER_R := 7.3
## The distributor's axis at the cap's foot, its towers' ring and tops, and the clamp bolt.
const SB_DIST := Vector3(8.87, 1.55, 13.0)
const SB_TOWER_R := 1.2
const SB_TOWER_TOP := 17.3
const SB_CLAMP_BOLT := Vector3(7.32, 1.55, 11.75)
## Where the plugs leave the right head's exhaust face (y, z), their way out on the right
## (mirrored on the left), and how far out along it the boots start.
const SB_PLUG_EXIT := Vector2(9.061, 5.541)
const SB_PLUG_DIR := Vector3(0.231, 0.963, -0.14)
const SB_PLUG_BOOT := 0.9
## The coil lead, from the top of the coil's tower (on the stock intake) to the top of the
## cap's middle tower: up and back off the coil, clear of the air cleaner's rim, and over the
## plug wires leaving the cap.
const SB_COIL_LEAD: Array[Vector3] = [Vector3(6.7, -1.9, 17.65), Vector3(6.95, -1.75, 18.15), Vector3(7.9, -0.2, 18.6), Vector3(8.87, 1.55, 18.3), Vector3(8.87, 1.55, 17.6)]
## Plug wires leave the cap out sideways behind the air cleaner (`SB_WIRE_BACK`: along,
## out from the middle, height), run forward over the valve cover (`SB_WIRE_OVER`), out
## over the exhaust (`SB_WIRE_BEND`) and hang down to the plugs, as (out from the middle,
## height); see `_sb_wire_stops()`.
const SB_WIRE_BACK := Vector3(7.6, 5.5, 15.6)
const SB_WIRE_OVER := Vector2(7.5, 14.4)
const SB_WIRE_BEND := Vector2(13.0, 11.8)
## How far the wires are lifted off the finned covers, which stand taller than the stamped.
const SB_WIRE_FINNED := 1.3
## Right-angle boots, in inches: from the boot's start to its corner and from there to its
## end. Their wires drop from over the cover in one curve: pulled out past the cover's edge
## (out, up) at the top, and in line with the boot this far from its end at the bottom.
const BOOT_CORNER := 0.75
const BOOT_LEG := 1.2
const BOOT_WIRE_OUT := Vector2(5.3, -1.0)
const BOOT_WIRE_IN := 1.5
## How far on past its boot's end, the way the boot leans, each wire leaves the run over
## the cover: a little, so the drop is one curve and neighbors stay apart.
const BOOT_WIRE_LEAD := 0.4
## With headers on, right-angle boots turn the wires up between the tubes: how far each
## leans back along the engine from upright (degrees, front plug first). Both sets of
## headers are clear of these.
const SB_BOOT_LEANS: Array[float] = [20.0, -45.0, 45.0, -50.0]
## Intake bolts: the right flange's front one and the left's back one, on the flange's
## face (y, z) and square to it.
const SB_INTAKE_BOLT_X := 9.42
const SB_INTAKE_BOLT := Vector2(3.674, 11.178)
const SB_INTAKE_NORMAL := Vector2(-0.615, 0.788)
## Head bolts, front and back on the intake face above the intake's flange.
const SB_HEAD_BOLT_X := 8.8
const SB_HEAD_BOLT := Vector2(5.289, 11.627)
## The engine's mount bolts, in the block's front face either side of the timing cover,
## as the '55-57 front mounts were (the side pads are out of sight from above): front
## face, out from the middle, height.
const SB_MOUNT := Vector3(-10.6, 6.8, 3.2)
## The camshaft lies in the valley once the intake is off: front, back, height.
const SB_CAM := Vector3(-9.3, 8.3, 9.45)
const SB_COVER_X := -11.4
const SB_BELT_X := -13.35
const SB_PULLEY_R := 3.2
## For the aftermarket intakes: where a runner meets its port on each head (out from the
## middle, height, and how steeply it climbs out of it), the floor over the valley
## (bottom, top, half wide), the thermostat housing's place, and the distributor's boss.
const SB_PORT := Vector3(4.15, 10.5, 53.0)
const SB_FLOOR := Vector3(9.81, 10.65, 3.0)
const SB_THERMOSTAT := Vector2(-8.9, 0.06)
const SB_DIST_BOSS_TOP := 10.95
const SB_HEADERS := {
	"shorty": "res://assets/parts/sbc-headers-shorty.glb",
	"long-tube": "res://assets/parts/sbc-headers-long.glb",
}
## The blower intake (tools/make_blower.py): the intake style, and on each small-block its
## model (manifold, blower, water outlet and the belt drive down to the crank) and its two
## carburetor pads in tandem on the blower's top. The Ford's pads are on the 302's deck.
const BLOWER := "blower"
const SB_BLOWER := "res://assets/parts/blower-sbc.glb"
const SB_BLOWER_PADS: Array[Vector3] = [Vector3(-6.6, 0.0, 21.65), Vector3(1.9, 0.0, 21.65)]
## Its two hold-down bolts, on the case's front right and back left studs' bosses (their
## nuts left out of the model): the intake's flange bolts are under the case.
const SB_BLOWER_BOLTS: Array[Vector3] = [Vector3(-6.97, 4.85, 14.95), Vector3(2.27, -4.85, 14.95)]
const SBF_BLOWER := "res://assets/parts/blower-sbf-%s.glb"
const SBF_BLOWER_PADS: Array[Vector3] = [Vector3(-1.15, 0.0, 22.35), Vector3(7.35, 0.0, 22.35)]
const SBF_BLOWER_BOLTS: Array[Vector3] = [Vector3(-1.52, 4.85, 15.65), Vector3(7.72, -4.85, 15.65)]
const HEMI_BLOWER_PADS: Array[Vector3] = [Vector3(-1.15, 0.0, 25.85), Vector3(7.35, 0.0, 25.85)]
const HEMI_BLOWER_BOLTS: Array[Vector3] = [Vector3(-1.52, 4.85, 19.15), Vector3(7.72, -4.85, 19.15)]
## Under the car: where each exhaust's outlet takes the head pipe on the right bank (x
## before the bank's offset), under the cast-iron manifold's middle or at the end of a
## header's collector; and the manifolds' run along the exhaust face.
const SB_OUTLETS := {
	"log": Vector3(0.0, 10.55, 3.3),
	"shorty": Vector3(6.6, 11.4, -6.43),
	"long-tube": Vector3(13.6, 11.2, -11.21),
}
const SB_EXHAUST_RUN := Vector3(9.0, 10.5, 6.0)
## Each bank's head and what goes on with it, by name with the bank after it.
const _SB_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "cylinder_head_holes", "spark_plug_base", "spark_plug_tip"]
## The valve covers, a part of their own: the stamped ones in the engine's model and the
## finned ones in theirs. What is under them is in a model of its own.
const _SB_NODES_COVERS: Array[String] = ["valve_cover", "valve_bolt", "valve_cover_body", "valve_cover_top", "valve_bolt_bar", "valve_cover_finned", "valve_cover_recess", "valve_cover_gasket"]
const SB_VALVE_GEAR := "res://assets/parts/sbc-valve-gear.glb"
## The covers' inner bolts, along from their bank's middle and in and up on the right, and
## how far the bolts' way up leans out. The hood screen draws these two on each cover, so
## the models' own there (the third and fourth of each cover's four) are left out.
const SB_COVER_BOLT_X := 4.4
const SB_COVER_BOLT := Vector2(5.828, 11.655)
const SB_COVER_NORMAL := Vector2(0.517, 0.856)
const SB_COVER_BOLTS_TURNED: Array[int] = [2, 3]
## From those bolts across to the covers' middle.
const SB_COVER_HALF := 2.1
## From the head to the bolts' seats: over the stamped covers' flange and spreader bars, and
## over the finned covers' gasket and thicker flange.
const SB_COVER_SEAT := 0.16
const SB_COVER_SEAT_FINNED := 0.45
const _SB_NODES_INTAKE: Array[String] = ["intake_manifold", "thermostat", "oil_filler"]
## The coil stands on the stock intake but comes off with the wires.
const _SB_NODES_COIL: Array[String] = ["ignition_coil"]
const _SB_NODES_CARB: Array[String] = ["carburetor", "carb_throat"]
const _SB_NODES_DISTRIBUTOR: Array[String] = ["distributor"]
const _SB_NODES_CLEANER: Array[String] = ["air_cleaner"]
const _SB_NODES_FRONT: Array[String] = ["belt", "alternator", "upper_pulley", "fan_", "accessory_bracket", "generator"]
## The crank's own balancer and pulley, which the built balancer stands in for, and the
## exhaust, which goes on with the heads.
const _SB_NODES_BALANCER: Array[String] = ["harmonic_balancer", "crank_pulley", "crank_bolt"]
const _SB_NODES_EXHAUST: Array[String] = ["exhaust"]

## The Ford small-block (260, 289, 302 and 351 W), laid out as tools/make_sbf.py builds its
## two models: the 302's deck (the 260 and 289 share it) and the 351's, 1.274 in taller.
## The numbers here are the 302's; on the 351 everything on the heads sits `SBF_LIFT` up
## and out with its bank, and what is in the valley that much up. Its right bank is the
## one ahead, its distributor at the front, its coil on the left head's front, its oil
## filler on the left valve cover and its breather on the right one.
const SBF_FAMILY := "ford-windsor"
const SBF_MODELS := {
	"res://assets/parts/engine-sbf-302.glb": "302",
	"res://assets/parts/engine-sbf-351.glb": "351",
}
const SBF_LIFT := {"302": 0.0, "351": 0.901}
const SBF_BORE_MID := -0.596
const SBF_BANK_SHIFT := -0.419
const SBF_BORES_X: Array[float] = [-6.57, -2.19, 2.19, 6.57]
const SBF_BLOCK_BACK := 9.91
const SBF_PAD := Vector3(-0.6, 0.0, 13.725)
## The distributor's axis at the cap's foot, its towers' ring and tops, its clamp bolt
## (ahead of it and to the right, out past the cap, where it shows from above).
const SBF_DIST := Vector3(-9.34, -0.89, 12.02)
const SBF_TOWER_R := 1.15
const SBF_TOWER_TOP := 15.52
const SBF_CLAMP_BOLT := Vector3(-11.377, 0.281, 10.87)
## The top of the coil's tower, on its bracket off the left head, and of the cap's middle one.
const SBF_COIL_TOP := Vector3(-11.6, -4.1, 14.65)
const SBF_CAP_MIDDLE_TOP := 15.82
## The plugs leave the right head's exhaust face (y, z) this far along from each bore
## (ahead on the right, behind on the left), pointing out, forward and up on the right.
const SBF_PLUG_EXIT := Vector2(8.17, 6.131)
const SBF_PLUG_SHIFT := -0.392
const SBF_PLUG_DIR := Vector3(-0.293, 0.93, 0.221)
## The plug wires leave the cap out sideways ahead of the air cleaner, under its rim.
const SBF_WIRE_LEAVE := Vector3(-9.3, 5.5, 14.8)
const SBF_WIRE_OVER := Vector2(7.0, 15.4)
const SBF_WIRE_BEND := Vector2(13.0, 12.2)
## Inside the finned covers' breather and oil filler, as `BBC_WIRE_INSIDE`.
const SBF_WIRE_INSIDE := 5.2
## Its right-angle boots with headers on, as `SB_BOOT_LEANS`, the right bank's and then the
## left's (its ports are behind the plugs on the right and ahead on the left), and how far
## out to their corners: close in, past the shorties' tubes.
const SBF_BOOT_LEANS: Array[float] = [-40.0, -25.0, -25.0, -25.0, 25.0, 25.0, 25.0, 35.0]
const SBF_BOOT_CORNER := 0.55
const SBF_INTAKE_BOLT_X := 9.445
const SBF_INTAKE_BOLT := Vector2(3.823, 11.247)
const SBF_INTAKE_NORMAL := Vector2(-0.707, 0.707)
const SBF_HEAD_BOLT_X := 8.76
const SBF_HEAD_BOLT := Vector2(4.954, 11.389)
## The side mounts' pads on the block's outer walls, the bolt square to the right one.
const SBF_MOUNT := Vector3(-3.3, 5.817, 1.227)
const SBF_MOUNT_DIR := Vector3(0.0, 0.668, -0.745)
const SBF_CAM := Vector3(-8.8, 8.4, 8.27)
## The balancer's back face, the timing cover's seal face it stands off (the crank's snout
## between), the belt's line and the crank pulley's radius.
const SBF_COVER_X := -13.45
const SBF_SEAL_X := -11.97
const SBF_BELT_X := -15.3
const SBF_PULLEY_R := 3.1
const SBF_PORT := Vector3(3.292, 10.575, 45.0)
const SBF_FLOOR := Vector3(9.07, 9.62, 2.232)
const SBF_THERMOSTAT := Vector2(-9.8, 2.4)
const SBF_DIST_BOSS_TOP := 9.92
## Under the car: each bank's cast-iron manifold's outlet flange (at the back on the right,
## the front on the left), its run along the face, and the header collectors' ends, the
## right bank's and the left's. All of them move with the heads.
const SBF_LOG_OUTLET := Vector3(7.645, 9.119, 2.385)
const SBF_LOG_OUTLET_LEFT_X := -8.837
const SBF_EXHAUST_RUN := Vector3(8.5, 9.12, 5.8)
const SBF_COLLECTOR_ENDS := {
	"shorty": [Vector3(13.445, 11.085, -0.278), Vector3(15.583, -9.754, 0.448)],
	"long-tube": [Vector3(14.356, 11.6, -7.904), Vector3(15.194, -11.6, -7.904)],
}
const _SBF_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "head_bolts", "spark_plug_base", "spark_plug_tip"]
## Its valve covers and what is under them, as the small-block Chevy's `SB_VALVE_GEAR` and
## on, a model of each for each deck: the hood screen turns the bolts at the covers' ends.
const SBF_VALVE_GEAR := "res://assets/parts/sbf-%s-valve-gear.glb"
const SBF_COVERS := {
	"finned": "res://assets/parts/sbf-%s-valve-covers-finned.glb",
	"cobra": "res://assets/parts/sbf-%s-valve-covers-cobra.glb",
	"power": "res://assets/parts/sbf-%s-valve-covers-power.glb",
}
const SBF_COVER_BOLT_X := 8.95
const SBF_COVER_BOLT := Vector2(5.773, 11.263)
const SBF_COVER_NORMAL := Vector2(0.571, 0.821)
const SBF_COVER_BOLTS_TURNED: Array[int] = [4, 5]
const SBF_COVER_HALF := 1.7
const SBF_COVER_SEAT := 0.1
const SBF_COVER_SEAT_FINNED := 0.31
## The stamped Power by Ford ones have a thinner flange than the finned ones.
const SBF_COVER_SEATS := {"power": 0.16}
const _SBF_NODES_COVERS: Array[String] = ["valve_cover", "valve_bolt", "valve_cover_body", "valve_cover_finned", "valve_cover_recess", "valve_cover_plate", "valve_cover_power", "valve_cover_gasket"]
## The oil filler on the left cover, the breather on the right.
const _SBF_NODES_COVER_LEFT: Array[String] = ["valve_cover_filler", "oil_filler_cap"]
const _SBF_NODES_COVER_RIGHT: Array[String] = ["valve_cover_breather"]
const _SBF_NODES_INTAKE: Array[String] = ["intake_manifold", "intake_bolts", "thermostat"]

## The 426 Hemi, laid out as tools/make_hemi.py builds its model: its own block on the
## raised-block wedge's dimensions, drawn as the small-blocks are though it is a big block.
## Its left bank is the one ahead, as the Chevy's; its distributor at the valley's right
## front, its coil on the left head's front, its thermostat on the water pump. The plugs
## are down tubes in the middle of the heads, so their wires come into seals on the valve
## covers' tops. The stock intake carries two four-barrels in tandem under one oval air
## cleaner; the model has the front one, which is set on each pad.
const HEMI_FAMILY := "chrysler-hemi"
const HEMI_MODEL := "res://assets/parts/engine-hemi-426.glb"
const HEMI_BORE_MID := -0.3
const HEMI_BANK_SHIFT := 0.47
const HEMI_BORES_X: Array[float] = [-7.2, -2.4, 2.4, 7.2]
const HEMI_BLOCK_BACK := 11.35
## The stock intake's two pads (their tops), front and back.
const HEMI_PADS: Array[Vector3] = [Vector3(-4.6, 0.0, 18.0), Vector3(3.6, 0.0, 18.0)]
const HEMI_CARB_TOP := 21.15
const HEMI_WINGNUT_TOP := 24.92
## The stock intake's bolts stand straight up on their bosses: the two that are turned.
const HEMI_STREET_BOLTS: Array[Vector3] = [Vector3(-3.48, 5.5, 16.32), Vector3(2.88, -5.5, 16.32)]
## The badge on the oval cleaner's lid, from the front pad: on the flat top ahead of the
## front wing nut, clear of the lid's sloping edge.
const HEMI_BADGE := Vector3(-3.0, 0.0, 3.32)
const HEMI_DIST := Vector3(-10.3, 2.3, 10.9)
const HEMI_TOWER_R := 1.15
const HEMI_TOWER_TOP := 16.5
const HEMI_CAP_MIDDLE_TOP := 16.8
const HEMI_CLAMP_BOLT := Vector3(-10.76, 0.767, 11.55)
const HEMI_COIL_TOP := Vector3(-12.4, -5.6, 18.15)
## The plugs' seals on the right stock cover's top (y, z), a little behind each bore (and
## ahead of it on the left, the heads being one casting turned round), and the way out of them.
const HEMI_PLUG_EXIT := Vector2(12.07, 16.702)
const HEMI_PLUG_SHIFT := 0.92
const HEMI_PLUG_DIR := Vector3(0.0, 0.436, 0.9)
## The wires leave ahead of the covers' fronts, run back along their tops and come down
## into the boots from above.
const HEMI_WIRE_LEAVE := Vector3(-11.0, 7.5, 19.5)
const HEMI_WIRE_OVER := Vector2(10.6, 19.8)
const HEMI_WIRE_BEND := Vector2(12.4, 20.2)
const HEMI_INTAKE_BOLT_X := 4.8
const HEMI_INTAKE_BOLT := Vector2(5.109, 15.433)
const HEMI_INTAKE_NORMAL := Vector2(-0.707, 0.707)
const HEMI_HEAD_BOLT_X := 9.6
const HEMI_HEAD_BOLT := Vector2(4.685, 11.897)
const HEMI_MOUNT := Vector3(-5.1, 8.684, 1.428)
const HEMI_MOUNT_DIR := Vector3(0.0, 0.894, -0.448)
const HEMI_CAM := Vector3(-10.6, 10.0, 6.4)
const HEMI_COVER_X := -12.6
const HEMI_SEAL_X := -12.3
const HEMI_BELT_X := -15.15
const HEMI_PULLEY_R := 3.5
const HEMI_PORT := Vector3(5.109, 15.433, 45.0)
const HEMI_FLOOR := Vector3(13.922, 14.472, 4.048)
const HEMI_THERMOSTAT := Vector2(-13.6, -2.0)
## The stock manifolds' outlets, the right bank's and the left's, where the head pipes
## bolt on, and the run along the exhaust face the under-car hot spot covers.
const HEMI_LOG_OUTLETS: Array[Vector3] = [Vector3(12.19, 12.2, 0.56), Vector3(11.25, -12.2, 0.56)]
const HEMI_EXHAUST_RUN := Vector3(9.0, 13.0, 7.0)
## The headers' collector ends (x along the bank, before its offset; |y|, z), where the
## head pipes bolt on.
const HEMI_COLLECTOR_ENDS := {
	"shorty": Vector3(2.01, 15.11, -1.72),
	"long-tube": Vector3(17.88, 14.77, -6.54),
}
## The speed parts' own models, and the pads of the intakes that are not the stock one's.
const HEMI_HEADERS := {
	"shorty": "res://assets/parts/hemi-426-headers-shorty.glb",
	"long-tube": "res://assets/parts/hemi-426-headers-long.glb",
}
const HEMI_INTAKES := {
	"hemi-aluminum": "res://assets/parts/hemi-426-intake-aluminum.glb",
	"hemi-crossram": "res://assets/parts/hemi-426-intake-crossram.glb",
	BLOWER: "res://assets/parts/blower-hemi-426.glb",
}
const HEMI_ALUMINUM_PADS: Array[Vector3] = [Vector3(-0.5, 0.0, 21.0)]
## The cross-ram's two, one on each side's plenum, staggered.
const HEMI_CROSSRAM_PADS: Array[Vector3] = [Vector3(-3.1, -3.1, 23.5), Vector3(3.1, 3.1, 23.5)]
const _HEMI_NODES_HEADS: Array[String] = ["cylinder_head", "head_bolts"]
## Its valve covers and what is under them, as the small-block Chevy's `SB_VALVE_GEAR` and
## on: the hood screen turns the end two of the three bolts on the valley side.
const HEMI_VALVE_GEAR := "res://assets/parts/hemi-426-valve-gear.glb"
const HEMI_COVER_BOLT_X := 4.8
const HEMI_COVER_BOLT := Vector2(6.922, 16.096)
const HEMI_COVER_NORMAL := Vector2(0.521, 0.854)
const HEMI_COVER_BOLTS_TURNED: Array[int] = [3, 5]
const HEMI_COVER_HALF := 4.2
const HEMI_COVER_SEAT := 0.12
const HEMI_COVER_SEAT_FINNED := 0.34
const _HEMI_NODES_COVERS: Array[String] = ["valve_cover", "valve_bolt", "valve_cover_body", "valve_cover_well", "valve_cover_finned", "valve_cover_recess", "valve_cover_gasket"]
const _HEMI_NODES_INTAKE: Array[String] = ["intake_manifold", "intake_bolts"]
## The Chevy big-block (396, 427 and 454 on the one deck), laid out as tools/make_bbc.py
## builds its model, drawn as the small-blocks are. Its left bank is the one ahead; its
## distributor at the valley's back, the coil on the stock intake behind the carburetor,
## the thermostat on the intake's front. The plugs come out of the exhaust face high over
## the ports, under the covers' outer edges; the head bolts that show are on the ledge
## down the heads' outer sides, square to the deck.
const BBC_FAMILY := "chevy-bbc"
const BBC_MODEL := "res://assets/parts/engine-bbc-454.glb"
const BBC_BORE_MID := -0.3
const BBC_BANK_SHIFT := 0.49
const BBC_BORES_X: Array[float] = [-7.26, -2.42, 2.42, 7.26]
const BBC_BLOCK_BACK := 11.8
const BBC_PAD := Vector3(-0.4, 0.0, 16.0)
const BBC_CARB_TOP := 19.15
const BBC_WINGNUT_TOP := 22.72
const BBC_CLEANER_R := 7.0
## The badge on the cleaner's flat lid, from the pad, ahead of the wing nut.
const BBC_BADGE := Vector3(-3.6, 0.0, 3.1)
## The distributor's axis at its boss's top, its towers' ring and tops, the middle tower's
## top, and the clamp bolt.
const BBC_DIST := Vector3(10.5, 1.2, 12.6)
const BBC_TOWER_R := 1.15
const BBC_TOWER_TOP := 18.2
const BBC_CAP_MIDDLE_TOP := 18.5
const BBC_CLAMP_BOLT := Vector3(11.32, -0.17, 13.25)
const BBC_COIL_TOP := Vector3(8.9, -2.5, 18.22)
const BBC_PLUG_EXIT := Vector2(11.079, 9.066)
const BBC_PLUG_DIR := Vector3(0.15, 0.932, 0.331)
## The wires leave the cap out over the covers' backs, run forward along the covers'
## tops, out past their outer edges and down onto the boots.
const BBC_WIRE_LEAVE := Vector3(9.9, 5.6, 17.35)
const BBC_WIRE_OVER := Vector2(9.6, 15.95)
const BBC_WIRE_BEND := Vector2(14.2, 12.8)
## How far along from a bank's middle they cross its cover at most, inside the oil filler
## and the breather near the covers' ends.
const BBC_WIRE_INSIDE := 4.8
const BBC_INTAKE_BOLT_X := 9.68
const BBC_INTAKE_BOLT := Vector2(3.889, 12.516)
const BBC_INTAKE_NORMAL := Vector2(-0.707, 0.707)
const BBC_HEAD_BOLT_X := 9.68
const BBC_HEAD_BOLT := Vector2(10.112, 5.515)
const BBC_HEAD_NORMAL := Vector2(0.707, 0.707)
## The side mounts' front bolt bosses, on the blocks' outer walls.
const BBC_MOUNT := Vector3(-6.3, 6.593, 1.033)
const BBC_MOUNT_DIR := Vector3(0.0, 0.676, -0.737)
const BBC_CAM := Vector3(-9.6, 9.6, 9.8)
const BBC_COVER_X := -12.6
const BBC_SEAL_X := -12.5
const BBC_BELT_X := -15.4
const BBC_PULLEY_R := 3.3
const BBC_PORT := Vector3(3.889, 12.516, 45.0)
const BBC_FLOOR := Vector3(10.97, 11.52, 2.8)
const BBC_THERMOSTAT := Vector2(-10.1, 0.0)
const BBC_DIST_BOSS_TOP := 12.6
## The stock manifolds' outlets, right bank's and left's, and their run along the face.
const BBC_LOG_OUTLETS: Array[Vector3] = [Vector3(8.95, 11.587, 2.4), Vector3(7.97, -11.587, 2.4)]
const BBC_EXHAUST_RUN := Vector3(9.0, 11.5, 6.0)
const BBC_COLLECTOR_ENDS := {
	"shorty": Vector3(11.697, 12.6, -3.449),
	"long-tube": Vector3(15.491, 12.6, -7.407),
}
const BBC_HEADERS := {
	"shorty": "res://assets/parts/bbc-454-headers-shorty.glb",
	"long-tube": "res://assets/parts/bbc-454-headers-long.glb",
}
## The blower intake on the big-block's own floor and flanges: its carburetor pads and the
## hold-down bolts on the case's studs, as the small-block's but from the case at -8.6, 15.3.
const BBC_BLOWER := "res://assets/parts/blower-bbc-454.glb"
const BBC_BLOWER_PADS: Array[Vector3] = [Vector3(-5.15, 0.0, 23.35), Vector3(3.35, 0.0, 23.35)]
const BBC_BLOWER_BOLTS: Array[Vector3] = [Vector3(-5.52, 4.85, 16.65), Vector3(3.72, -4.85, 16.65)]
const _BBC_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "head_bolts", "spark_plug_base", "spark_plug_tip"]
## Its valve covers and what is under them, as the small-block's `SB_VALVE_GEAR` and on: the
## hood screen turns the end two of each cover's four inner bolts.
const BBC_VALVE_GEAR := "res://assets/parts/bbc-454-valve-gear.glb"
const BBC_COVER_BOLT_X := 7.7
const BBC_COVER_BOLT := Vector2(5.822, 12.953)
const BBC_COVER_NORMAL := Vector2(0.42, 0.907)
const BBC_COVER_BOLTS_TURNED: Array[int] = [4, 7]
const BBC_COVER_HALF := 2.97
const BBC_COVER_SEAT := 0.12

## Chrysler's B and RB wedges, laid out as tools/make_wedge.py builds its two models: the
## 440's raised deck and the 383's low one, 0.745 in shorter. The numbers here are the
## 440's; on the 383 everything on the heads sits `WEDGE_LIFT` down and in with its bank,
## and what is in the valley that much down. Its left bank is the one ahead; its distributor
## leans 45 degrees to the right out of the block's right front, its coil stands on the
## valley pan's front, its thermostat on the water pump. The plugs come out under the ports,
## pointing down, with the cast-iron manifolds arching out over them.
const WEDGE_FAMILY := "chrysler-wedge"
const WEDGE_MODELS := {
	"res://assets/parts/engine-wedge-440.glb": "440",
	"res://assets/parts/engine-wedge-383.glb": "383",
}
const WEDGE_LIFT := {"440": 0.0, "383": -0.527}
const WEDGE_BORE_MID := -0.3
const WEDGE_BANK_SHIFT := 0.47
const WEDGE_BORES_X: Array[float] = [-7.2, -2.4, 2.4, 7.2]
const WEDGE_BLOCK_BACK := 11.35
const WEDGE_PAD := Vector3(-0.2, 0.0, 14.673)
const WEDGE_CARB_TOP := 17.27
const WEDGE_WINGNUT_TOP := 20.62
const WEDGE_CLEANER_R := 7.25
const WEDGE_BADGE := Vector3(-3.8, 0.0, 3.2)
## The four-barrel's hold-down nuts, on its base flange's corner studs.
const WEDGE_CARB_NUT := Vector3(2.4, 2.15, 0.34)
## The distributor at the top of its boss, its way up, its towers' ring and how far up it
## their tops are, the middle one's, and the clamp bolt.
const WEDGE_DIST := Vector3(-10.72, 1.66, 10.6)
const WEDGE_DIST_AXIS := Vector3(0.0, 0.7071, 0.7071)
const WEDGE_TOWER_R := 1.08
const WEDGE_TOWER_UP := 5.05
const WEDGE_CAP_MIDDLE_UP := 5.25
const WEDGE_CLAMP_BOLT := Vector3(-10.52, 1.112, 11.94)
const WEDGE_COIL_TOP := Vector3(-9.62, -3.2, 17.309)
const WEDGE_PLUG_EXIT := Vector2(9.769, 7.35)
const WEDGE_PLUG_DIR := Vector3(0.0, 0.741, -0.671)
## The wires leave the cap ahead of the covers' fronts (the left bank's crossing first over
## the thermostat, ahead of the coil), run back along the covers' tops, out over the
## manifolds and down outside them, and come in under them to the boots.
const WEDGE_WIRE_CROSS := Vector3(-11.9, -1.5, 15.2)
const WEDGE_WIRE_LEAVE := Vector3(-10.9, 7.6, 15.1)
const WEDGE_WIRE_OVER := Vector2(9.4, 14.95)
const WEDGE_WIRE_BEND := Vector2(16.3, 11.1)
const WEDGE_WIRE_UNDER := Vector2(16.3, 7.3)
## Each plug's wire's way down from the cover past the exhaust, by its style, the right bank's four
## and then the left's, as short as clears the exhaust and every cover: past the cover's edge and
## by the plug (|y|, z, |y|, z), how far out it runs straight into the boot, and how far back along
## the bank it goes to pass a tube or a manifold's outlet.
const WEDGE_WIRE_DROPS := {
	"log": [
		[15.43, 11.25, 15.25, 7.12, 0.35, 0.0],
		[16.59, 9.34, 14.98, 6.82, 0.84, -0.11],
		[13.88, 11.37, 14.18, 6.57, 1.16, 2.56],
		[14.79, 10.58, 14.89, 6.76, 1.8, -0.22],
		[14.79, 10.35, 15.0, 7.0, 0.39, -0.03],
		[16.29, 9.19, 15.48, 7.25, 0.37, -0.07],
		[16.37, 9.13, 14.74, 6.48, 0.81, 0.02],
		[14.6, 11.92, 15.54, 7.64, 0.4, 0.01],
	],
	"shorty": [
		[13.37, 12.51, 12.06, 6.06, 0.35, 0.22],
		[13.49, 11.73, 12.21, 6.07, 0.35, 0.0],
		[13.5, 11.71, 12.06, 6.05, 0.35, 0.2],
		[13.96, 11.19, 12.56, 6.34, 0.35, -0.03],
		[13.76, 11.35, 13.42, 5.8, 0.86, -0.63],
		[14.29, 10.89, 14.45, 6.89, 0.36, -0.11],
		[13.5, 11.74, 12.26, 6.58, 0.38, 1.0],
		[13.19, 12.93, 12.28, 6.28, 0.36, 0.0],
	],
	"long-tube": [
		[13.04, 12.84, 13.71, 6.13, 0.97, -0.83],
		[14.79, 10.35, 14.86, 7.16, 0.36, 0.0],
		[13.73, 11.33, 12.18, 6.13, 0.35, 0.24],
		[13.83, 11.25, 12.13, 6.06, 0.35, 0.02],
		[13.78, 11.35, 13.82, 5.88, 1.02, -0.02],
		[14.49, 10.77, 14.91, 7.25, 0.36, -0.03],
		[13.39, 11.8, 11.94, 5.89, 0.36, 0.22],
		[13.18, 12.94, 12.28, 6.28, 0.36, 0.01],
	],
}
const WEDGE_INTAKE_BOLT_X := 7.1
const WEDGE_INTAKE_BOLT := Vector2(4.904, 12.244)
const WEDGE_INTAKE_NORMAL := Vector2(-0.707, 0.707)
const WEDGE_HEAD_BOLT_X := 8.68
const WEDGE_HEAD_BOLT := Vector2(10.115, 6.848)
const WEDGE_HEAD_NORMAL := Vector2(0.707, 0.707)
## The mount bolts, through the front lug under each deck's edge, on its front face.
const WEDGE_MOUNT := Vector3(-7.675, 9.244, 4.549)
const WEDGE_MOUNT_DIR := Vector3(-1.0, 0.0, 0.0)
const WEDGE_CAM := Vector3(-8.4, 8.8, 9.0)
const WEDGE_COVER_X := -12.6
const WEDGE_SEAL_X := -12.3
const WEDGE_BELT_X := -15.15
const WEDGE_PULLEY_R := 3.45
const WEDGE_PORT := Vector3(4.974, 12.173, 45.0)
const WEDGE_FLOOR := Vector3(10.88, 11.08, 4.29)
const WEDGE_THERMOSTAT := Vector2(-12.6, 0.0)
## The cast-iron manifolds' outlets, the right bank's between its back two ports and the
## left's behind its last, and their run along the face; the headers' collector ends, the right
## bank's and the left's, which move with the heads too.
const WEDGE_LOG_OUTLETS: Array[Vector3] = [Vector3(4.79, 9.754, 3.125), Vector3(10.09, -11.493, 2.716)]
const WEDGE_EXHAUST_RUN := Vector3(9.4, 12.9, 6.8)
const WEDGE_COLLECTOR_ENDS := {
	"shorty": [Vector3(3.997, 13.48, -2.202), Vector3(10.547, -13.67, -2.149)],
	"long-tube": [Vector3(16.76, 13.56, -8.095), Vector3(15.82, -13.56, -8.095)],
}
## The speed parts' own models, by deck, and the pads of the intakes that are not the
## stock one's: the single-plane, two four-barrels in line, and the Six Pack's three
## two-barrels, whose nuts are on its pads' studs.
const WEDGE_HEADERS := {
	"shorty": "res://assets/parts/wedge-%s-headers-shorty.glb",
	"long-tube": "res://assets/parts/wedge-%s-headers-long.glb",
}
## Its valve covers and what is under them, as the small-block Ford's: the hood screen turns
## the two bolts on the valley side.
const WEDGE_VALVE_GEAR := "res://assets/parts/wedge-%s-valve-gear.glb"
const WEDGE_COVERS := {
	"finned": "res://assets/parts/wedge-%s-valve-covers-finned.glb",
	"cast": "res://assets/parts/wedge-%s-valve-covers-cast.glb",
	"connection": "res://assets/parts/wedge-%s-valve-covers-connection.glb",
}
const WEDGE_COVER_BOLT_X := 4.8
const WEDGE_COVER_BOLT := Vector2(7.081, 12.206)
const WEDGE_COVER_NORMAL := Vector2(0.556, 0.831)
const WEDGE_COVER_BOLTS_TURNED: Array[int] = [4, 5]
const WEDGE_COVER_HALF := 3.0
const WEDGE_COVER_SEAT := 0.1
const WEDGE_COVER_SEAT_FINNED := 0.34
const WEDGE_COVER_SEATS := {"connection": 0.16}
const WEDGE_INTAKES := {
	"wedge-single": "res://assets/parts/wedge-%s-intake-single.glb",
	"wedge-dualquad": "res://assets/parts/wedge-%s-intake-dualquad.glb",
	"wedge-sixpack": "res://assets/parts/wedge-%s-intake-sixpack.glb",
	BLOWER: "res://assets/parts/blower-wedge-%s.glb",
}
const WEDGE_PADS := {
	"wedge-single": [Vector3(-0.2, 0.0, 17.973)],
	"wedge-dualquad": [Vector3(-4.4, 0.0, 15.873), Vector3(4.0, 0.0, 15.873)],
	"wedge-sixpack": [Vector3(-5.88, 0.0, 16.123), Vector3(-0.3, 0.0, 16.123), Vector3(4.62, 0.0, 16.123)],
	BLOWER: [Vector3(-1.15, 0.0, 23.25), Vector3(7.35, 0.0, 23.25)],
}
const WEDGE_TWO_NUT := Vector3(1.81, 2.58, 0.5)
const WEDGE_BLOWER_BOLTS: Array[Vector3] = [Vector3(-1.52, 4.85, 16.55), Vector3(7.72, -4.85, 16.55)]
const _WEDGE_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "head_bolts", "head_bolt_washers", "spark_plug_base", "spark_plug_tip"]
const _WEDGE_NODES_COVERS: Array[String] = ["valve_cover", "valve_bolt", "valve_cover_body", "valve_cover_finned", "valve_cover_recess", "valve_cover_chrome", "valve_cover_chrome_cap", "valve_cover_grommet", "valve_cover_gasket"]
## The filler cap and the PCV valve on the right cover, the vent or the breather on the left.
const _WEDGE_NODES_COVER_RIGHT: Array[String] = ["oil_filler_cap", "valve_cover_filler_neck", "valve_cover_pcv"]
const _WEDGE_NODES_COVER_LEFT: Array[String] = ["valve_cover_vent", "valve_cover_breather"]
const _WEDGE_NODES_INTAKE: Array[String] = ["intake_manifold", "intake_bolts", "intake_pan_bolts"]


## Ford's FE (the 352, 390, 427 and 428), laid out as tools/make_fe.py builds its one model.
## Its right bank is the one ahead, its distributor upright at the left front through the
## intake, its coil on the left head's front, its thermostat on the intake's front face. Its
## plugs come up between the exhaust ports, leaning toward their bank's middle. Its intake
## reaches out over the heads and carries the inner side of the valve covers, so the covers
## come off before it (`GameState.covers_on_intake()`).
const FE_FAMILY := "ford-fe"
const FE_MODEL := "res://assets/parts/engine-fe.glb"
const FE_BANK_SHIFT := -0.44
const FE_BORES_X: Array[float] = [-6.945, -2.315, 2.315, 6.945]
const FE_BLOCK_BACK := 10.89
const FE_PAD := Vector3(0.09, 0.0, 13.8)
const FE_CARB_TOP := 16.45
const FE_WINGNUT_TOP := 20.02
## Clear of the distributor's towers, which stand up into a bigger one.
const FE_CLEANER_R := 7.9
const FE_TWIN_CLEANER_R := 3.7
const FE_BADGE := Vector3(-3.6, 0.0, 3.43)
const FE_CARB_NUT := Vector3(2.4, 2.15, 0.5)
const FE_TWO_NUT := Vector3(1.81, 2.58, 0.5)
const FE_DIST := Vector3(-9.455, -1.57, 10.95)
const FE_TOWER_R := 1.12
const FE_TOWER_TOP := 16.85
const FE_CLAMP_BOLT := Vector3(-8.844, 0.07, 11.35)
const FE_COIL_TOP := Vector3(-12.05, -8.322, 11.904)
const FE_CAP_MIDDLE_TOP := 16.9
## Where the plugs come out of the heads, along from their bank's middle, and there (|y|, z).
const FE_PLUG_X: Array[float] = [-6.4, -1.8, 1.8, 6.4]
const FE_PLUG_EXIT := Vector2(9.864, 7.276)
const FE_PLUG_DIR := Vector3(0.259, 0.933, 0.25)
## The wires leave the cap low, under the air cleaner's snorkel and the blower's snout.
const FE_WIRE_RISE := 0.15
const FE_WIRE_TURN := 1.0
const FE_WIRE_LEAVE := Vector3(-9.0, 7.4, 15.55)
const FE_WIRE_CROWN := Vector2(9.0, 15.25)
const FE_WIRE_OVER := Vector2(11.0, 14.75)
## The filler cap on the left cover and the PCV valve or breather on the right one.
const FE_WIRE_CAPS := {
	"": [Vector3(-1.0, -4.96, 1.5), Vector3(1.0, 5.95, 1.05)],
	"finned": [Vector3(-1.0, -4.35, 1.2), Vector3(1.0, 4.35, 1.2)],
	"power": [Vector3(-1.0, -4.06, 1.2), Vector3(1.0, 4.06, 1.2)],
}
const FE_WIRE_BEND := Vector2(13.3, 11.6)
const FE_INTAKE_BOLT_X := 9.8
const FE_INTAKE_BOLT := Vector2(5.147, 11.934)
const FE_INTAKE_NORMAL := Vector2(-0.707, 0.707)
const FE_HEAD_BOLT_X := 9.26
const FE_HEAD_BOLT := Vector2(10.189, 6.908)
const FE_HEAD_NORMAL := Vector2(0.707, 0.707)
## The front one of each side's two mount bosses, low on the block's outer wall.
const FE_MOUNT := Vector3(-2.75, 6.116, 1.549)
const FE_MOUNT_DIR := Vector3(0.0, 0.707, -0.707)
const FE_CAM := Vector3(-8.6, 8.8, 8.65)
const FE_COVER_X := -13.1
const FE_SEAL_X := -12.75
const FE_BELT_X := -15.95
const FE_PULLEY_R := 3.41
const FE_PORT := Vector3(5.323, 11.758, 45.0)
const FE_FLOOR := Vector3(9.18, 10.7, 5.0)
const FE_THERMOSTAT := Vector2(-11.0, 1.95)
## The cast-iron manifolds' outlets, the right bank's and the left's, and their run along the
## face; the headers' collector ends.
const FE_LOG_OUTLETS: Array[Vector3] = [Vector3(14.249, 10.552, 0.12), Vector3(8.437, -8.303, 0.385)]
const FE_EXHAUST_RUN := Vector3(8.6, 11.0, 6.0)
const FE_COLLECTOR_ENDS := {
	"shorty": [Vector3(5.536, 12.7, -2.349), Vector3(6.416, -12.7, -2.349)],
	"long-tube": [Vector3(17.216, 12.5, -10.406), Vector3(18.096, -12.5, -10.406)],
}
const FE_HEADERS := {
	"shorty": "res://assets/parts/fe-headers-shorty.glb",
	"long-tube": "res://assets/parts/fe-headers-long.glb",
}
## Its valve covers and what is under them: the hood screen turns the two outer bolts, on the
## head.
const FE_VALVE_GEAR := "res://assets/parts/fe-valve-gear.glb"
const FE_COVERS := {
	"finned": "res://assets/parts/fe-valve-covers-finned.glb",
	"power": "res://assets/parts/fe-valve-covers-power.glb",
}
const FE_COVER_BOLT_X := 4.28
const FE_COVER_BOLT := Vector2(10.632, 10.001)
const FE_COVER_NORMAL := Vector2(0.53, 0.848)
const FE_COVER_BOLTS_TURNED: Array[int] = [0, 1]
const FE_COVER_HALF := -2.5
const FE_COVER_SEAT := 0.1
const FE_COVER_SEAT_FINNED := 0.3
const FE_COVER_SEATS := {"power": 0.14}
const FE_WEBERS := "fe-weber"
const FE_INTAKES := {
	"fe-single": "res://assets/parts/fe-intake-single.glb",
	"fe-dualquad": "res://assets/parts/fe-intake-dualquad.glb",
	"fe-tripower": "res://assets/parts/fe-intake-tripower.glb",
	FE_WEBERS: "res://assets/parts/fe-intake-weber.glb",
	BLOWER: "res://assets/parts/blower-fe.glb",
}
## The Webers stand two to a bank, the right bank's first, on their gaskets; their outer screws
## are as on the VW.
const FE_PADS := {
	"fe-dualquad": [Vector3(-3.75, 0.0, 13.8), Vector3(3.85, 0.0, 13.8)],
	"fe-tripower": [Vector3(-4.05, 0.0, 13.8), Vector3(1.1, 0.0, 13.8), Vector3(6.25, 0.0, 13.8)],
	FE_WEBERS: [Vector3(-5.24, 4.6, 13.56), Vector3(4.36, 4.6, 13.56), Vector3(-4.36, -4.6, 13.56), Vector3(5.24, -4.6, 13.56)],
	BLOWER: [Vector3(-1.15, 0.0, 24.25), Vector3(7.35, 0.0, 24.25)],
}
const FE_WEBER_NUTS: Array[Vector3] = [Vector3(-3.248, 1.26, 0.42), Vector3(3.248, 1.26, 0.42)]
const FE_BLOWER_BOLTS: Array[Vector3] = [Vector3(-1.52, 4.85, 17.55), Vector3(7.72, -4.85, 17.55)]
const _FE_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "head_bolts", "head_bolt_washers", "spark_plug_base", "spark_plug_tip"]
const _FE_NODES_COVERS: Array[String] = ["valve_cover", "valve_bolt", "valve_cover_body", "valve_cover_finned", "valve_cover_groove", "valve_cover_power", "valve_cover_gasket"]
## The PCV valve or the breather on the right cover, the filler cap on the left.
const _FE_NODES_COVER_RIGHT: Array[String] = ["valve_cover_pcv", "valve_cover_breather"]
const _FE_NODES_COVER_LEFT: Array[String] = ["oil_filler_cap", "valve_cover_filler_neck"]
const _FE_NODES_INTAKE: Array[String] = ["intake_manifold", "intake_bolts", "intake_bolt_washers", "intake_plugs", "intake_breather", "thermostat"]
## What joins the Webers, in their intake's model: the linkage and the fuel line.
const _FE_NODES_LINKAGE: Array[String] = ["linkage", "fuel_"]

## Studebaker's V8, laid out as tools/make_stude.py builds its three models: the 232 of 1951,
## the plain 289 of 1963-64 and the R4 (304.5 cubic inches). They share one block and heads, so
## their intakes, each with its carburetor and air cleaner, and their exhaust manifolds go on
## any of them. Its right bank sits behind, its distributor stands at the back of the valley,
## its thermostat is in the water manifold on the block's front, and its coil is on the
## firewall. The carburetors are models of their own.
const STUDE_FAMILY := "studebaker-v8"
const STUDE_232 := "res://assets/parts/engine-studebaker-232.glb"
const STUDE_289 := "res://assets/parts/engine-studebaker-289.glb"
const STUDE_R4 := "res://assets/parts/engine-studebaker.glb"
const STUDE_BANK_SHIFT := 0.49
const STUDE_BORES_X: Array[float] = [-6.75, -2.25, 2.25, 6.75]
const STUDE_BLOCK_BACK := 10.72
## Each intake's model, by style: the 289's four-barrel, the 232's two-barrel and the R4's two
## four-barrels, and their pads.
const STUDE_TWO_BARREL := "stude-2bbl"
const STUDE_DUAL_QUAD := "stude-dualquad"
const STUDE_INTAKES := {
	"iron4": STUDE_289,
	STUDE_TWO_BARREL: STUDE_232,
	STUDE_DUAL_QUAD: STUDE_R4,
}
const STUDE_PADS := {
	"iron4": [Vector3(0.0, 0.0, 13.1)],
	STUDE_TWO_BARREL: [Vector3(-0.4, 0.0, 13.1)],
	STUDE_DUAL_QUAD: [Vector3(-3.85, 0.0, 14.6), Vector3(3.85, 0.0, 14.6)],
}
## The Carter AFB's and the Stromberg WW's heights over their pads, and their nuts.
const STUDE_FOUR_MODEL := "res://assets/parts/carb-afb.glb"
const STUDE_FOUR_HIGH := 2.65
const STUDE_TWO_HIGH := 6.1
const STUDE_FOUR_NUT := Vector3(2.4, 2.15, 0.5)
const STUDE_TWO_NUT := Vector3(0.98, 1.83, 0.38)
## The stock air cleaner that goes with each intake: the wing nuts on its lid, and where the
## engine's badge lies on it. The 232's oil bath one stands behind its carburetor and has none.
const STUDE_CLEANERS := {
	"iron4": {"nuts": [Vector3(0.0, 0.0, 19.95)], "badge": Vector3(-3.95, 0.0, 19.98)},
	STUDE_TWO_BARREL: {"nuts": [Vector3(3.8, 5.8, 23.68)]},
	STUDE_DUAL_QUAD: {"nuts": [Vector3(-2.6, 0.0, 19.3), Vector3(2.6, 0.0, 19.3)], "badge": Vector3(-6.6, 0.0, 19.43)},
}
const STUDE_CLEANER_R := 6.4
const STUDE_TWIN_CLEANER_R := 3.7
const STUDE_DIST := Vector3(9.0, 0.0, 12.25)
const STUDE_TOWER_R := 1.1
const STUDE_TOWER_TOP := 14.65
const STUDE_CLAMP_BOLT := Vector3(9.0, 1.7, 9.33)
const STUDE_CAP_MIDDLE_TOP := 14.75
## The coil on the firewall behind the engine: the top of its tower.
const STUDE_COIL := Vector3(28.6, -4.0, 14.6)
const STUDE_PLUG_X: Array[float] = [-6.5, -2.6, 2.6, 6.5]
const STUDE_PLUG_EXIT := Vector2(9.758, 7.297)
const STUDE_PLUG_DIR := Vector3(0.0, 0.993, 0.117)
## The plug wires go in a bundle over the back end of each valve cover and forward outside it:
## how far back from the bank's middle the front plug's wire crosses, where they leave the cap's
## side, the cover's crown and shoulder they pass over (how far out, height), and the lowest
## one's run along the outside.
const STUDE_WIRE_BACK := 7.3
const STUDE_WIRE_LEAVE := Vector2(5.0, 14.95)
const STUDE_WIRE_CROWN := Vector2(8.6, 14.4)
const STUDE_WIRE_OVER := Vector2(11.4, 13.05)
const STUDE_WIRE_RUN := Vector2(11.65, 9.95)
const STUDE_WIRE_RUN_232 := Vector2(11.25, 9.95)
const STUDE_BOOT_CORNER := 0.6
const STUDE_INTAKE_BOLT_X := 6.3
const STUDE_INTAKE_BOLT := Vector2(4.94, 12.086)
const STUDE_INTAKE_NORMAL := Vector2(-0.501, 0.865)
const STUDE_HEAD_BOLT_X := 9.03
const STUDE_HEAD_BOLT := Vector2(10.193, 8.213)
const STUDE_HEAD_NORMAL := Vector2(0.707, 0.707)
## The front one of each side's two mount bosses, low on the block's outer wall.
const STUDE_MOUNT := Vector3(-6.6, 6.218, 1.905)
const STUDE_MOUNT_DIR := Vector3(0.0, 0.675, -0.738)
const STUDE_CAM := Vector3(-7.9, 7.4, 9.95)
const STUDE_COVER_X := -11.35
const STUDE_SEAL_X := -11.05
const STUDE_BELT_X := -15.1
const STUDE_PULLEY_R := 4.0
const STUDE_VALVE_GEAR := "res://assets/parts/studebaker-valve-gear.glb"
const STUDE_COVER_BOLT_X := 6.75
const STUDE_COVER_BOLT := Vector2(10.686, 12.708)
const STUDE_COVER_NORMAL := Vector2(0.707, 0.707)
const STUDE_COVER_HALF := -0.32
const STUDE_COVER_SEAT := 0.15
## The exhaust: the short iron manifolds of the 232 and the 289, and the R4's long ones.
const STUDE_CAST_HEADERS := "stude-cast"
const STUDE_OUTLETS := {
	"log": [Vector3(0.49, 8.87, 0.9), Vector3(-0.49, -8.87, 0.9)],
	STUDE_CAST_HEADERS: [Vector3(0.49, 6.73, -2.65), Vector3(-0.49, -6.73, -2.65)],
}
const STUDE_EXHAUST_RUN := Vector3(8.8, 10.6, 5.5)
const _STUDE_NODES_HEADS: Array[String] = ["cylinder_head", "spark_plug", "head_bolts", "head_bolt_washers", "spark_plug_base", "spark_plug_tip"]
const _STUDE_NODES_COVERS: Array[String] = ["valve_cover", "valve_bolt", "valve_cover_body", "valve_cover_bolt_seats"]
const _STUDE_NODES_COVER_RIGHT: Array[String] = ["oil_filler_cap_1", "oil_filler_top_1"]
const _STUDE_NODES_COVER_LEFT: Array[String] = ["oil_filler_cap_-1", "oil_filler_top_-1"]
const _STUDE_NODES_INTAKE: Array[String] = ["intake_manifold", "intake_bolts", "intake_clamps"]


## Where things are on one small-block's model, in inches from the crank.
class SmallBlock:
	extends RefCounted
	var family: String
	## The bores' middle along the crank, and how far the right bank's sit behind it (the
	## left's ahead); a Ford's right bank is the one ahead, so its shift is negative.
	var bore_mid: float
	var bank_shift: float
	var bores_x: Array[float]
	var block_back: float
	var pad: Vector3
	var carb_top: float
	var wingnut_top: float
	var cleaner_r: float = SB_CLEANER_R
	## How big round the cleaners over two four-barrels are.
	var twin_cleaner_r: float = 4.0
	var dist: Vector3
	var tower_r: float
	var tower_top: float
	var clamp_bolt: Vector3
	## The distributor's way up, for one that leans; `tower_top` is up it from `dist`.
	var dist_axis: Vector3 = Vector3(0.0, 0.0, 1.0)
	## Whether the points distributor's cap keeps its model's color (Chrysler's tan) rather
	## than black.
	var points_cap_own: bool = false
	## The plugs: where they leave the right head's exhaust face (y, z), how far along from
	## their bores (mirrored on the left), their way out on the right, whether its along
	## part is mirrored on the left too, and how far out the boots start.
	var plug_exit: Vector2
	var plug_shift: float = 0.0
	## Where each comes out along from its bank's middle, when they lean toward it (the FE's);
	## empty for the bores' own places.
	var plug_x: Array[float] = []
	var plug_dir: Vector3
	var plug_dir_mirrored: bool = false
	var plug_boot: float = SB_PLUG_BOOT
	## Whether the boots sit on the valve covers, so as high as the ones fitted.
	var plugs_on_covers: bool = false
	var coil_lead: Array[Vector3]
	## Whether the coil stands on the stock intake (so goes with it) or off the engine.
	var coil_on_intake: bool
	## How far up out of the cap's towers the wires go before they turn.
	var wire_rise: float = 0.5
	## Above zero for wires that run along the valve cover's inner edge and turn out over
	## it this far ahead of the plug, past the filler cap and the breather on top.
	var wire_turn: float = 0.0
	## Those wires' way over the cover's crown, as (how far out, height).
	var wire_crown: Vector2
	## What stands on the covers in their way, by the covers' style: (bank, middle along the
	## engine, half its length). A wire goes past the nearer end of it.
	var wire_caps: Dictionary = {}
	var wire_leave: Vector3
	var wire_over: Vector2
	var wire_bend: Vector2
	## How far along from a bank's middle the wires cross its cover at most, 0 for anywhere.
	var wire_inside: float = 0.0
	## Where the wires to the bank away from a leaning cap cross the engine first, and where
	## wires pass outside a manifold to come in under it; none when zero.
	var wire_cross: Vector3 = Vector3.ZERO
	var wire_under: Vector2 = Vector2.ZERO
	## Each plug's own way for its wire past the exhaust, as `WEDGE_WIRE_DROPS`, and how far that
	## moves with the deck; empty for the one way `wire_bend` and `wire_under` give them all.
	var wire_drops: Dictionary = {}
	var wire_drops_out: Vector2 = Vector2.ZERO
	var intake_bolt_x: float
	var intake_bolt: Vector2
	var intake_normal: Vector2
	var head_bolt_x: float
	var head_bolt: Vector2
	## The head bolts' way out (y, z on the right), when not the intake face's normal.
	var head_normal: Vector2 = Vector2.ZERO
	## A mount bolt on the right (mirrored across on the left) and its way out.
	var mount: Vector3
	var mount_dir: Vector3
	## Whether the mounts sit back and ahead with their banks.
	var mount_banked: bool = false
	## A four-barrel's hold-down nut from its pad, and a two-barrel's when its pads are not
	## the built two-barrel's own size (its base then reaches out to them).
	var four_nut: Vector3 = Vector3(2.58, 2.58, 0.75)
	var two_nut: Vector3 = Vector3.ZERO
	## The nuts of carburetors with a model and a base of their own, by the intake's style, on the
	## right bank (mirrored on the left), and the nodes of its model that join them.
	var style_nuts: Dictionary = {}
	var nodes_linkage: Array[String] = []
	## The same in the engine's own model, for its stock intake.
	var nodes_stock_linkage: Array[String] = []
	## The four-barrel's own model, on an engine whose model has none, and how high a two-barrel
	## with one stands over its pad when not as high as the built one.
	var four_model: String = ""
	var two_high: float = 0.0
	var cam: Vector3
	var cover_x: float
	var seal_x: float
	var belt_x: float
	var pulley_r: float
	var port: Vector3
	var valley_floor: Vector3
	var thermostat: Vector2
	var dist_boss_top: float
	## Models of the speed parts by the part's style (headers) or finish (heads).
	var headers: Dictionary = {}
	var covers: Dictionary = {}
	var intakes: Dictionary = {}
	## Under the car: each manifold style's outlets, the right bank's and the left's.
	var outlets: Dictionary = {}
	var exhaust_run: Vector3
	var nodes_heads: Array[String]
	## Valve covers that are a part of their own (`GameState.SLOT_COVERS`): their nodes, the
	## model of what is under them, and their bolts as `head_bolt_x` and on have the heads'.
	## None on the engines whose covers are on their heads.
	var nodes_covers: Array[String] = []
	var valve_gear: String = ""
	var cover_bolt_x: float
	var cover_bolt: Vector2
	var cover_normal: Vector2
	## Which of each cover's bolts in its model those are, how far across from them the
	## cover's middle is, and how high the stock covers' and the finned ones' seats are over
	## the head.
	var cover_bolts_turned: Array[int] = []
	var cover_half: float
	var cover_seat: float
	var cover_seat_finned: float = SB_COVER_SEAT_FINNED
	## The seats of the styles that sit neither way.
	var cover_seats: Dictionary = {}
	## The stock intake's style (its model is the engine's), the pads of intakes whose
	## pads are not the stock one's (by style, in inches), how many carburetors the stock
	## air cleaner covers, and where the engine's badge lies on it from the first pad.
	var stock_intake: String = "iron4"
	var style_pads: Dictionary = {}
	## The two turned bolts of intakes held down by upright ones, by style, in inches.
	var style_bolts: Dictionary = {}
	var cleaner_carbs: int = 1
	## The stock air cleaner by the intake it goes with, where each intake has its own: its wing
	## nuts and the engine's badge on it. It is drawn from the intake's model.
	var cleaners: Dictionary = {}
	var badge: Vector3 = Vector3(-3.6, 0.0, 3.74)
	## How far over the boot's end a wire comes in: above it on the small-blocks, whose
	## plugs lie out of the heads' sides; on the Hemi none, its boots stand up.
	var wire_drop: float = 0.5
	## How far off the cover, along its bolts' way up, the wires are lifted when the covers are
	## not the stamped ones.
	var wire_finned: float = 0.0
	## Right-angle boots for the headers, as `SB_BOOT_LEANS` (one bank's for both, or the
	## right's and then the left's); empty where the boots are straight whatever the exhaust.
	var boot_leans: Array[float] = []
	var boot_corner: float = BOOT_CORNER
	## Whether they are right-angle ones whatever the exhaust.
	var boots_always: bool = false
	## Where wires that go over the covers' back ends cross them (`STUDE_WIRE_BACK`), 0 for
	## the others, and the lowest one's run along the outside.
	var wire_back: float = 0.0
	var wire_run: Vector2 = Vector2.ZERO
	## The top of a coil on the firewall, which has no model; none when zero.
	var wall_coil: Vector3 = Vector3.ZERO
	var nodes_cover_right: Array[String] = []
	var nodes_cover_left: Array[String] = []
	var nodes_intake: Array[String]
	## The blower's two hold-down bolts (in place of the intake's flange bolts).
	var blower_bolts: Array[Vector3] = []

	## `x` along the engine as the bores are numbered, moved to bank `side`'s bores.
	func bank_x(side: float, x: float) -> float:
		return x + bore_mid + side * bank_shift

	## The distributor's frame: its way up as Z, X along the engine.
	func dist_basis() -> Basis:
		var up := dist_axis.normalized()
		return Basis(Vector3.RIGHT, up.cross(Vector3.RIGHT), up)

	## Where bank `side`'s plugs come out, along the engine, front to back.
	func plugs_x(side: float) -> Array[float]:
		var out: Array[float] = []
		for x in (plug_x if not plug_x.is_empty() else bores_x):
			out.append(bank_x(side, x + side * plug_shift))
		return out

	## The way out of the plug on bank `side` at `x` along the engine.
	func plug_way(side: float, x: float) -> Vector3:
		if not plug_x.is_empty():
			return Vector3(-plug_dir.x * signf(x - bank_x(side, 0.0)), plug_dir.y * side, plug_dir.z)
		return Vector3(plug_dir.x * (side if plug_dir_mirrored else 1.0), plug_dir.y * side, plug_dir.z)

	## The model of `part`, valve covers of their own: the part's, or the engine's own for
	## its `style` where the decks' differ. Empty for the stock ones, in the engine's model.
	func cover_model(part: Dictionary) -> String:
		return str(part.get("model", covers.get(str(part.get("style", "")), "")))

	## How high the seat of `part`, valve covers of their own, is over the head.
	func cover_seat_of(part: Dictionary) -> float:
		if cover_model(part).is_empty():
			return cover_seat
		return float(cover_seats.get(str(part.get("style", "")), cover_seat_finned))

	## What comes off with valve covers that are a part of their own, the oil filler and the
	## breather on them too.
	func nodes_on_covers() -> Array[String]:
		var out: Array[String] = []
		if not nodes_covers.is_empty():
			out.append_array(nodes_covers + nodes_cover_right + nodes_cover_left)
		return out

	## Everything the long block leaves to the other parts' rigs.
	func nodes_off_block() -> Array[String]:
		var out: Array[String] = []
		for nodes: Array[String] in [nodes_heads, nodes_covers, nodes_cover_right, nodes_cover_left, nodes_intake, nodes_stock_linkage, _SB_NODES_COIL, _SB_NODES_CARB, _SB_NODES_DISTRIBUTOR, _SB_NODES_CLEANER, _SB_NODES_FRONT, _SB_NODES_BALANCER, _SB_NODES_EXHAUST]:
			out.append_array(nodes)
		return out


static var _small_blocks: Dictionary = {}


## The layout of `engine`'s model when it is a small-block drawn from its own model, else null.
static func small_block_of(engine: Dictionary) -> SmallBlock:
	var family := GameState.engine_family(engine)
	var model := str(engine.get("model", ""))
	var key := ""
	if family == SB_FAMILY:
		key = SB_MODEL
	elif family == SBF_FAMILY and SBF_MODELS.has(model):
		key = model
	elif family == HEMI_FAMILY:
		key = HEMI_MODEL
	elif family == BBC_FAMILY:
		key = BBC_MODEL
	elif family == FE_FAMILY:
		key = FE_MODEL
	elif family == WEDGE_FAMILY and WEDGE_MODELS.has(model):
		key = model
	elif family == STUDE_FAMILY:
		key = model
	if key.is_empty():
		return null
	if not _small_blocks.has(key):
		if key == SB_MODEL:
			_small_blocks[key] = _chevy_layout()
		elif key == HEMI_MODEL:
			_small_blocks[key] = _hemi_layout()
		elif key == BBC_MODEL:
			_small_blocks[key] = _big_block_layout()
		elif key == FE_MODEL:
			_small_blocks[key] = _fe_layout()
		elif family == STUDE_FAMILY:
			_small_blocks[key] = _studebaker_layout(key)
		elif WEDGE_MODELS.has(key):
			_small_blocks[key] = _wedge_layout(str(WEDGE_MODELS[key]))
		else:
			_small_blocks[key] = _windsor_layout(str(SBF_MODELS[key]))
	return _small_blocks[key]


static func _chevy_layout() -> SmallBlock:
	var sb := SmallBlock.new()
	sb.family = SB_FAMILY
	sb.bore_mid = SB_BORE_MID
	sb.bank_shift = SB_BANK_SHIFT
	sb.bores_x = SB_BORES_X
	sb.block_back = SB_BLOCK_BACK
	sb.pad = SB_PAD
	sb.carb_top = SB_CARB_TOP
	sb.wingnut_top = SB_WINGNUT_TOP
	sb.dist = SB_DIST
	sb.tower_r = SB_TOWER_R
	sb.tower_top = SB_TOWER_TOP
	sb.clamp_bolt = SB_CLAMP_BOLT
	sb.plug_exit = SB_PLUG_EXIT
	sb.plug_dir = SB_PLUG_DIR
	sb.coil_lead = SB_COIL_LEAD
	sb.coil_on_intake = true
	sb.wire_leave = SB_WIRE_BACK
	sb.wire_over = SB_WIRE_OVER
	sb.wire_bend = SB_WIRE_BEND
	sb.wire_finned = SB_WIRE_FINNED
	sb.boot_leans = SB_BOOT_LEANS
	sb.intake_bolt_x = SB_INTAKE_BOLT_X
	sb.intake_bolt = SB_INTAKE_BOLT
	sb.intake_normal = SB_INTAKE_NORMAL
	sb.head_bolt_x = SB_HEAD_BOLT_X
	sb.head_bolt = SB_HEAD_BOLT
	sb.mount = SB_MOUNT
	sb.mount_dir = Vector3(-1.0, 0.0, 0.0)
	sb.cam = SB_CAM
	sb.cover_x = SB_COVER_X
	sb.seal_x = SB_COVER_X
	sb.belt_x = SB_BELT_X
	sb.pulley_r = SB_PULLEY_R
	sb.port = SB_PORT
	sb.valley_floor = SB_FLOOR
	sb.thermostat = SB_THERMOSTAT
	sb.dist_boss_top = SB_DIST_BOSS_TOP
	sb.headers = SB_HEADERS
	sb.intakes = {BLOWER: SB_BLOWER}
	sb.style_pads = {BLOWER: SB_BLOWER_PADS}
	sb.blower_bolts = SB_BLOWER_BOLTS
	for style: String in SB_OUTLETS:
		var p: Vector3 = SB_OUTLETS[style]
		sb.outlets[style] = [Vector3(sb.bank_x(1.0, p.x), p.y, p.z), Vector3(sb.bank_x(-1.0, p.x), -p.y, p.z)]
	sb.exhaust_run = SB_EXHAUST_RUN
	sb.nodes_heads = _SB_NODES_HEADS
	sb.nodes_covers = _SB_NODES_COVERS
	sb.valve_gear = SB_VALVE_GEAR
	sb.cover_bolt_x = SB_COVER_BOLT_X
	sb.cover_bolt = SB_COVER_BOLT
	sb.cover_normal = SB_COVER_NORMAL
	sb.cover_bolts_turned = SB_COVER_BOLTS_TURNED
	sb.cover_half = SB_COVER_HALF
	sb.cover_seat = SB_COVER_SEAT
	sb.nodes_intake = _SB_NODES_INTAKE
	return sb


## The Ford on `deck` ("302" or "351"): the 302's numbers, and on the 351 its heads and
## what is on them `SBF_LIFT` up and out, what is in the valley that much up.
static func _windsor_layout(deck: String) -> SmallBlock:
	var lift := float(SBF_LIFT[deck])
	var on_head := Vector2(lift, lift)
	var up := Vector3(0.0, 0.0, lift)
	var sb := SmallBlock.new()
	sb.family = SBF_FAMILY
	sb.bore_mid = SBF_BORE_MID
	sb.bank_shift = SBF_BANK_SHIFT
	sb.bores_x = SBF_BORES_X
	sb.block_back = SBF_BLOCK_BACK
	sb.pad = SBF_PAD + up
	# The Chevy's carburetor and cleaner, set on this pad.
	sb.carb_top = sb.pad.z + SB_CARB_TOP - SB_PAD.z
	sb.wingnut_top = sb.pad.z + SB_WINGNUT_TOP - SB_PAD.z
	sb.dist = SBF_DIST + up
	sb.tower_r = SBF_TOWER_R
	sb.tower_top = SBF_TOWER_TOP + lift
	sb.clamp_bolt = SBF_CLAMP_BOLT + up
	sb.plug_exit = SBF_PLUG_EXIT + on_head
	sb.plug_shift = SBF_PLUG_SHIFT
	sb.plug_dir = SBF_PLUG_DIR
	sb.plug_dir_mirrored = true
	# The coil lead: up off the coil, across over the front of the left valve cover, and
	# down onto the cap's middle tower.
	var coil := SBF_COIL_TOP + Vector3(0.0, -lift, lift)
	var cap := Vector3(SBF_DIST.x, SBF_DIST.y, SBF_CAP_MIDDLE_TOP + lift)
	sb.coil_lead = [coil, coil + Vector3(0.1, 0.15, 0.5), (coil + cap) * 0.5 + Vector3(0.0, 0.0, 0.9), cap + Vector3(0.0, 0.0, 0.7), cap]
	sb.coil_on_intake = false
	sb.wire_leave = SBF_WIRE_LEAVE + up
	sb.wire_over = SBF_WIRE_OVER + on_head
	sb.wire_bend = SBF_WIRE_BEND + on_head
	sb.wire_inside = SBF_WIRE_INSIDE
	sb.wire_finned = SB_WIRE_FINNED
	sb.boot_leans = SBF_BOOT_LEANS
	sb.boot_corner = SBF_BOOT_CORNER
	sb.intake_bolt_x = SBF_INTAKE_BOLT_X
	sb.intake_bolt = SBF_INTAKE_BOLT + on_head
	sb.intake_normal = SBF_INTAKE_NORMAL
	sb.head_bolt_x = SBF_HEAD_BOLT_X
	sb.head_bolt = SBF_HEAD_BOLT + on_head
	# The pads are low on the walls, which only lean out more under a taller deck.
	sb.mount = SBF_MOUNT + Vector3(0.0, 0.15 * lift, 0.15 * lift)
	sb.mount_dir = SBF_MOUNT_DIR
	sb.cam = SBF_CAM + up
	sb.cover_x = SBF_COVER_X
	sb.seal_x = SBF_SEAL_X
	sb.belt_x = SBF_BELT_X
	sb.pulley_r = SBF_PULLEY_R
	sb.port = SBF_PORT + Vector3(lift, lift, 0.0)
	sb.valley_floor = SBF_FLOOR + Vector3(lift, lift, lift)
	sb.thermostat = SBF_THERMOSTAT
	sb.dist_boss_top = SBF_DIST_BOSS_TOP + lift
	sb.headers = {
		"shorty": "res://assets/parts/sbf-%s-headers-shorty.glb" % deck,
		"long-tube": "res://assets/parts/sbf-%s-headers-long.glb" % deck,
	}
	for style: String in SBF_COVERS:
		sb.covers[style] = str(SBF_COVERS[style]) % deck
	sb.nodes_covers = _SBF_NODES_COVERS
	sb.valve_gear = SBF_VALVE_GEAR % deck
	sb.cover_bolt_x = SBF_COVER_BOLT_X
	sb.cover_bolt = SBF_COVER_BOLT + on_head
	sb.cover_normal = SBF_COVER_NORMAL
	sb.cover_bolts_turned = SBF_COVER_BOLTS_TURNED
	sb.cover_half = SBF_COVER_HALF
	sb.cover_seat = SBF_COVER_SEAT
	sb.cover_seat_finned = SBF_COVER_SEAT_FINNED
	sb.cover_seats = SBF_COVER_SEATS
	sb.intakes = {"sbf-aluminum": "res://assets/parts/sbf-%s-intake-aluminum.glb" % deck, BLOWER: SBF_BLOWER % deck}
	var blower_pads: Array[Vector3] = []
	for p: Vector3 in SBF_BLOWER_PADS:
		blower_pads.append(p + up)
	sb.style_pads = {BLOWER: blower_pads}
	for p: Vector3 in SBF_BLOWER_BOLTS:
		sb.blower_bolts.append(p + up)
	var outlet := SBF_LOG_OUTLET + Vector3(0.0, lift, lift)
	sb.outlets["log"] = [outlet, Vector3(SBF_LOG_OUTLET_LEFT_X, -outlet.y, outlet.z)]
	for style: String in SBF_COLLECTOR_ENDS:
		var right: Vector3 = SBF_COLLECTOR_ENDS[style][0]
		var left: Vector3 = SBF_COLLECTOR_ENDS[style][1]
		sb.outlets[style] = [right + Vector3(0.0, lift, lift), left + Vector3(0.0, -lift, lift)]
	sb.exhaust_run = SBF_EXHAUST_RUN + Vector3(0.0, lift, lift)
	sb.nodes_heads = _SBF_NODES_HEADS
	sb.nodes_cover_right = _SBF_NODES_COVER_RIGHT
	sb.nodes_cover_left = _SBF_NODES_COVER_LEFT
	sb.nodes_intake = _SBF_NODES_INTAKE
	return sb


static func _hemi_layout() -> SmallBlock:
	var sb := SmallBlock.new()
	sb.family = HEMI_FAMILY
	sb.bore_mid = HEMI_BORE_MID
	sb.bank_shift = HEMI_BANK_SHIFT
	sb.bores_x = HEMI_BORES_X
	sb.block_back = HEMI_BLOCK_BACK
	sb.pad = HEMI_PADS[0]
	sb.carb_top = HEMI_CARB_TOP
	sb.wingnut_top = HEMI_WINGNUT_TOP
	sb.dist = HEMI_DIST
	sb.tower_r = HEMI_TOWER_R
	sb.tower_top = HEMI_TOWER_TOP
	sb.clamp_bolt = HEMI_CLAMP_BOLT
	sb.plug_exit = HEMI_PLUG_EXIT
	sb.plug_shift = HEMI_PLUG_SHIFT
	sb.plug_dir = HEMI_PLUG_DIR
	sb.plugs_on_covers = true
	sb.plug_boot = 0.1
	# The coil lead: up off the coil, across over the left cover's front, down onto the
	# cap's middle tower.
	var cap := Vector3(HEMI_DIST.x, HEMI_DIST.y, HEMI_CAP_MIDDLE_TOP)
	sb.coil_lead = [HEMI_COIL_TOP, HEMI_COIL_TOP + Vector3(0.1, 0.15, 0.5), (HEMI_COIL_TOP + cap) * 0.5 + Vector3(0.0, 0.0, 1.2), cap + Vector3(0.0, 0.0, 0.7), cap]
	sb.coil_on_intake = false
	sb.wire_leave = HEMI_WIRE_LEAVE
	sb.wire_over = HEMI_WIRE_OVER
	sb.wire_bend = HEMI_WIRE_BEND
	sb.wire_drop = 0.0
	sb.intake_bolt_x = HEMI_INTAKE_BOLT_X
	sb.intake_bolt = HEMI_INTAKE_BOLT
	sb.intake_normal = HEMI_INTAKE_NORMAL
	sb.head_bolt_x = HEMI_HEAD_BOLT_X
	sb.head_bolt = HEMI_HEAD_BOLT
	sb.mount = HEMI_MOUNT
	sb.mount_dir = HEMI_MOUNT_DIR
	sb.cam = HEMI_CAM
	sb.cover_x = HEMI_COVER_X
	sb.seal_x = HEMI_SEAL_X
	sb.belt_x = HEMI_BELT_X
	sb.pulley_r = HEMI_PULLEY_R
	sb.port = HEMI_PORT
	sb.valley_floor = HEMI_FLOOR
	sb.thermostat = HEMI_THERMOSTAT
	sb.dist_boss_top = HEMI_DIST.z
	sb.stock_intake = "hemi-dualquad"
	sb.style_pads = {"hemi-dualquad": HEMI_PADS, "hemi-aluminum": HEMI_ALUMINUM_PADS, "hemi-crossram": HEMI_CROSSRAM_PADS, BLOWER: HEMI_BLOWER_PADS}
	sb.style_bolts = {"hemi-dualquad": HEMI_STREET_BOLTS}
	sb.headers = HEMI_HEADERS
	sb.intakes = HEMI_INTAKES
	sb.blower_bolts = HEMI_BLOWER_BOLTS
	sb.cleaner_carbs = 2
	sb.badge = HEMI_BADGE
	sb.outlets["log"] = HEMI_LOG_OUTLETS
	for style: String in HEMI_COLLECTOR_ENDS:
		var p: Vector3 = HEMI_COLLECTOR_ENDS[style]
		sb.outlets[style] = [Vector3(sb.bank_x(1.0, p.x), p.y, p.z), Vector3(sb.bank_x(-1.0, p.x), -p.y, p.z)]
	sb.exhaust_run = HEMI_EXHAUST_RUN
	sb.nodes_heads = _HEMI_NODES_HEADS
	sb.nodes_covers = _HEMI_NODES_COVERS
	sb.valve_gear = HEMI_VALVE_GEAR
	sb.cover_bolt_x = HEMI_COVER_BOLT_X
	sb.cover_bolt = HEMI_COVER_BOLT
	sb.cover_normal = HEMI_COVER_NORMAL
	sb.cover_bolts_turned = HEMI_COVER_BOLTS_TURNED
	sb.cover_half = HEMI_COVER_HALF
	sb.cover_seat = HEMI_COVER_SEAT
	sb.cover_seat_finned = HEMI_COVER_SEAT_FINNED
	sb.nodes_cover_right = _SBF_NODES_COVER_RIGHT
	sb.nodes_cover_left = _SBF_NODES_COVER_LEFT
	sb.nodes_intake = _HEMI_NODES_INTAKE
	return sb


static func _big_block_layout() -> SmallBlock:
	var sb := SmallBlock.new()
	sb.family = BBC_FAMILY
	sb.bore_mid = BBC_BORE_MID
	sb.bank_shift = BBC_BANK_SHIFT
	sb.bores_x = BBC_BORES_X
	sb.block_back = BBC_BLOCK_BACK
	sb.pad = BBC_PAD
	sb.carb_top = BBC_CARB_TOP
	sb.wingnut_top = BBC_WINGNUT_TOP
	sb.cleaner_r = BBC_CLEANER_R
	sb.badge = BBC_BADGE
	sb.dist = BBC_DIST
	sb.tower_r = BBC_TOWER_R
	sb.tower_top = BBC_TOWER_TOP
	sb.clamp_bolt = BBC_CLAMP_BOLT
	sb.plug_exit = BBC_PLUG_EXIT
	sb.plug_dir = BBC_PLUG_DIR
	# The coil lead: up off the coil, over toward the cap behind the air cleaner's rim,
	# and down onto the cap's middle tower.
	var cap := Vector3(BBC_DIST.x, BBC_DIST.y, BBC_CAP_MIDDLE_TOP)
	sb.coil_lead = [BBC_COIL_TOP, BBC_COIL_TOP + Vector3(0.2, 0.15, 0.5), (BBC_COIL_TOP + cap) * 0.5 + Vector3(0.0, 0.0, 0.9), cap + Vector3(0.0, 0.0, 0.7), cap]
	sb.coil_on_intake = true
	sb.wire_leave = BBC_WIRE_LEAVE
	sb.wire_over = BBC_WIRE_OVER
	sb.wire_bend = BBC_WIRE_BEND
	sb.wire_inside = BBC_WIRE_INSIDE
	sb.intake_bolt_x = BBC_INTAKE_BOLT_X
	sb.intake_bolt = BBC_INTAKE_BOLT
	sb.intake_normal = BBC_INTAKE_NORMAL
	sb.head_bolt_x = BBC_HEAD_BOLT_X
	sb.head_bolt = BBC_HEAD_BOLT
	sb.head_normal = BBC_HEAD_NORMAL
	sb.mount = BBC_MOUNT
	sb.mount_dir = BBC_MOUNT_DIR
	sb.cam = BBC_CAM
	sb.cover_x = BBC_COVER_X
	sb.seal_x = BBC_SEAL_X
	sb.belt_x = BBC_BELT_X
	sb.pulley_r = BBC_PULLEY_R
	sb.port = BBC_PORT
	sb.valley_floor = BBC_FLOOR
	sb.thermostat = BBC_THERMOSTAT
	sb.dist_boss_top = BBC_DIST_BOSS_TOP
	sb.headers = BBC_HEADERS
	sb.intakes = {BLOWER: BBC_BLOWER}
	sb.style_pads = {BLOWER: BBC_BLOWER_PADS}
	sb.blower_bolts = BBC_BLOWER_BOLTS
	sb.outlets["log"] = BBC_LOG_OUTLETS
	for style: String in BBC_COLLECTOR_ENDS:
		var p: Vector3 = BBC_COLLECTOR_ENDS[style]
		sb.outlets[style] = [Vector3(sb.bank_x(1.0, p.x), p.y, p.z), Vector3(sb.bank_x(-1.0, p.x), -p.y, p.z)]
	sb.exhaust_run = BBC_EXHAUST_RUN
	sb.nodes_heads = _BBC_NODES_HEADS
	sb.nodes_covers = _SB_NODES_COVERS
	sb.valve_gear = BBC_VALVE_GEAR
	sb.cover_bolt_x = BBC_COVER_BOLT_X
	sb.cover_bolt = BBC_COVER_BOLT
	sb.cover_normal = BBC_COVER_NORMAL
	sb.cover_bolts_turned = BBC_COVER_BOLTS_TURNED
	sb.cover_half = BBC_COVER_HALF
	sb.cover_seat = BBC_COVER_SEAT
	sb.nodes_cover_right = _SBF_NODES_COVER_RIGHT
	sb.nodes_cover_left = _SBF_NODES_COVER_LEFT
	sb.nodes_intake = _SBF_NODES_INTAKE
	return sb


static func _wedge_layout(deck: String) -> SmallBlock:
	var lift: float = WEDGE_LIFT[deck]
	var up := Vector3(0.0, 0.0, lift)
	var out := Vector2(lift, lift)
	var sb := SmallBlock.new()
	sb.family = WEDGE_FAMILY
	sb.bore_mid = WEDGE_BORE_MID
	sb.bank_shift = WEDGE_BANK_SHIFT
	sb.bores_x = WEDGE_BORES_X
	sb.block_back = WEDGE_BLOCK_BACK
	sb.pad = WEDGE_PAD + up
	sb.carb_top = WEDGE_CARB_TOP + lift
	sb.wingnut_top = WEDGE_WINGNUT_TOP + lift
	sb.cleaner_r = WEDGE_CLEANER_R
	sb.badge = WEDGE_BADGE
	sb.four_nut = WEDGE_CARB_NUT
	sb.two_nut = WEDGE_TWO_NUT
	# The distributor slides down its own lean with the deck.
	var slide := Vector3(0.0, lift, lift)
	sb.dist = WEDGE_DIST + slide
	sb.dist_axis = WEDGE_DIST_AXIS
	sb.tower_r = WEDGE_TOWER_R
	sb.tower_top = sb.dist.z + WEDGE_TOWER_UP
	sb.clamp_bolt = WEDGE_CLAMP_BOLT + slide
	sb.plug_exit = WEDGE_PLUG_EXIT + out
	sb.plug_dir = WEDGE_PLUG_DIR
	# The coil lead: up off the coil, over toward the cap and in along its lean onto the
	# middle tower.
	var axis := WEDGE_DIST_AXIS.normalized()
	var coil := WEDGE_COIL_TOP + Vector3(0.0, -lift, lift)
	var cap := sb.dist + axis * WEDGE_CAP_MIDDLE_UP
	sb.coil_lead = [coil, coil + Vector3(-0.05, 0.15, 0.5), (coil + cap) * 0.5 + Vector3(-0.1, 1.0, 1.9), cap + axis * 0.8, cap]
	sb.coil_on_intake = false
	sb.wire_cross = WEDGE_WIRE_CROSS + up
	sb.wire_leave = WEDGE_WIRE_LEAVE + slide
	sb.wire_over = WEDGE_WIRE_OVER + out
	sb.wire_bend = WEDGE_WIRE_BEND + out
	sb.wire_under = WEDGE_WIRE_UNDER + out
	sb.wire_drops = WEDGE_WIRE_DROPS
	sb.wire_drops_out = out
	sb.wire_drop = 0.0
	sb.points_cap_own = true
	sb.intake_bolt_x = WEDGE_INTAKE_BOLT_X
	sb.intake_bolt = WEDGE_INTAKE_BOLT + out
	sb.intake_normal = WEDGE_INTAKE_NORMAL
	sb.head_bolt_x = WEDGE_HEAD_BOLT_X
	sb.head_bolt = WEDGE_HEAD_BOLT + out
	sb.head_normal = WEDGE_HEAD_NORMAL
	sb.mount = WEDGE_MOUNT + slide
	sb.mount_dir = WEDGE_MOUNT_DIR
	sb.mount_banked = true
	sb.cam = WEDGE_CAM + up
	sb.cover_x = WEDGE_COVER_X
	sb.seal_x = WEDGE_SEAL_X
	sb.belt_x = WEDGE_BELT_X
	sb.pulley_r = WEDGE_PULLEY_R
	sb.port = WEDGE_PORT + Vector3(lift, lift, 0.0)
	sb.valley_floor = WEDGE_FLOOR + Vector3(lift, lift, lift)
	sb.thermostat = WEDGE_THERMOSTAT
	sb.dist_boss_top = sb.dist.z
	for style: String in WEDGE_HEADERS:
		sb.headers[style] = str(WEDGE_HEADERS[style]) % deck
	for style: String in WEDGE_COVERS:
		sb.covers[style] = str(WEDGE_COVERS[style]) % deck
	sb.nodes_covers = _WEDGE_NODES_COVERS
	sb.valve_gear = WEDGE_VALVE_GEAR % deck
	sb.cover_bolt_x = WEDGE_COVER_BOLT_X
	sb.cover_bolt = WEDGE_COVER_BOLT + out
	sb.cover_normal = WEDGE_COVER_NORMAL
	sb.cover_bolts_turned = WEDGE_COVER_BOLTS_TURNED
	sb.cover_half = WEDGE_COVER_HALF
	sb.cover_seat = WEDGE_COVER_SEAT
	sb.cover_seat_finned = WEDGE_COVER_SEAT_FINNED
	sb.cover_seats = WEDGE_COVER_SEATS
	for style: String in WEDGE_INTAKES:
		sb.intakes[style] = str(WEDGE_INTAKES[style]) % deck
	for style: String in WEDGE_PADS:
		var pads: Array[Vector3] = []
		for p: Vector3 in WEDGE_PADS[style]:
			pads.append(p + up)
		sb.style_pads[style] = pads
	for p in WEDGE_BLOWER_BOLTS:
		sb.blower_bolts.append(p + up)
	sb.outlets["log"] = [WEDGE_LOG_OUTLETS[0] + slide, WEDGE_LOG_OUTLETS[1] + Vector3(0.0, -lift, lift)]
	for style: String in WEDGE_COLLECTOR_ENDS:
		var right: Vector3 = WEDGE_COLLECTOR_ENDS[style][0]
		var left: Vector3 = WEDGE_COLLECTOR_ENDS[style][1]
		sb.outlets[style] = [right + slide, left + Vector3(0.0, -lift, lift)]
	sb.exhaust_run = WEDGE_EXHAUST_RUN + slide
	sb.nodes_heads = _WEDGE_NODES_HEADS
	sb.nodes_cover_right = _WEDGE_NODES_COVER_RIGHT
	sb.nodes_cover_left = _WEDGE_NODES_COVER_LEFT
	sb.nodes_intake = _WEDGE_NODES_INTAKE
	return sb


static func _fe_layout() -> SmallBlock:
	var sb := SmallBlock.new()
	sb.family = FE_FAMILY
	sb.bore_mid = 0.0
	sb.bank_shift = FE_BANK_SHIFT
	sb.bores_x = FE_BORES_X
	sb.block_back = FE_BLOCK_BACK
	sb.pad = FE_PAD
	sb.carb_top = FE_CARB_TOP
	sb.wingnut_top = FE_WINGNUT_TOP
	sb.cleaner_r = FE_CLEANER_R
	sb.twin_cleaner_r = FE_TWIN_CLEANER_R
	sb.badge = FE_BADGE
	sb.four_nut = FE_CARB_NUT
	sb.two_nut = FE_TWO_NUT
	sb.dist = FE_DIST
	sb.tower_r = FE_TOWER_R
	sb.tower_top = FE_TOWER_TOP
	sb.clamp_bolt = FE_CLAMP_BOLT
	sb.plug_x = FE_PLUG_X
	sb.plug_exit = FE_PLUG_EXIT
	sb.plug_dir = FE_PLUG_DIR
	# The coil lead: up off the coil, over the left cover's front and down into the cap's middle.
	var cap := Vector3(FE_DIST.x, FE_DIST.y, FE_CAP_MIDDLE_TOP)
	sb.coil_lead = [FE_COIL_TOP, FE_COIL_TOP + Vector3(0.0, -0.15, 0.6), Vector3(-11.6, -5.6, 15.9), cap + Vector3(-0.25, -0.5, 0.4), cap]
	sb.coil_on_intake = false
	sb.wire_rise = FE_WIRE_RISE
	sb.wire_turn = FE_WIRE_TURN
	sb.wire_crown = FE_WIRE_CROWN
	sb.wire_caps = FE_WIRE_CAPS
	sb.wire_leave = FE_WIRE_LEAVE
	sb.wire_over = FE_WIRE_OVER
	sb.wire_bend = FE_WIRE_BEND
	sb.intake_bolt_x = FE_INTAKE_BOLT_X
	sb.intake_bolt = FE_INTAKE_BOLT
	sb.intake_normal = FE_INTAKE_NORMAL
	sb.head_bolt_x = FE_HEAD_BOLT_X
	sb.head_bolt = FE_HEAD_BOLT
	sb.head_normal = FE_HEAD_NORMAL
	sb.mount = FE_MOUNT
	sb.mount_dir = FE_MOUNT_DIR
	sb.cam = FE_CAM
	sb.cover_x = FE_COVER_X
	sb.seal_x = FE_SEAL_X
	sb.belt_x = FE_BELT_X
	sb.pulley_r = FE_PULLEY_R
	sb.port = FE_PORT
	sb.valley_floor = FE_FLOOR
	sb.thermostat = FE_THERMOSTAT
	sb.dist_boss_top = FE_DIST.z
	sb.headers = FE_HEADERS
	sb.covers = FE_COVERS
	sb.nodes_covers = _FE_NODES_COVERS
	sb.valve_gear = FE_VALVE_GEAR
	sb.cover_bolt_x = FE_COVER_BOLT_X
	sb.cover_bolt = FE_COVER_BOLT
	sb.cover_normal = FE_COVER_NORMAL
	sb.cover_bolts_turned = FE_COVER_BOLTS_TURNED
	sb.cover_half = FE_COVER_HALF
	sb.cover_seat = FE_COVER_SEAT
	sb.cover_seat_finned = FE_COVER_SEAT_FINNED
	sb.cover_seats = FE_COVER_SEATS
	sb.intakes = FE_INTAKES
	sb.style_pads = FE_PADS
	sb.style_nuts = {FE_WEBERS: FE_WEBER_NUTS}
	sb.nodes_linkage = _FE_NODES_LINKAGE
	sb.blower_bolts = FE_BLOWER_BOLTS
	sb.outlets["log"] = FE_LOG_OUTLETS
	for style: String in FE_COLLECTOR_ENDS:
		sb.outlets[style] = FE_COLLECTOR_ENDS[style]
	sb.exhaust_run = FE_EXHAUST_RUN
	sb.nodes_heads = _FE_NODES_HEADS
	sb.nodes_cover_right = _FE_NODES_COVER_RIGHT
	sb.nodes_cover_left = _FE_NODES_COVER_LEFT
	sb.nodes_intake = _FE_NODES_INTAKE
	return sb


## The three Studebakers differ in what they came with and in their covers' bolts, and the 232's
## generator leaves no room for straight boots.
static func _studebaker_layout(model: String) -> SmallBlock:
	var sb := SmallBlock.new()
	sb.family = STUDE_FAMILY
	sb.bank_shift = STUDE_BANK_SHIFT
	sb.bores_x = STUDE_BORES_X
	sb.block_back = STUDE_BLOCK_BACK
	for style: String in STUDE_INTAKES:
		if STUDE_INTAKES[style] == model:
			sb.stock_intake = style
	sb.intakes = STUDE_INTAKES
	sb.style_pads = STUDE_PADS
	sb.pad = STUDE_PADS[sb.stock_intake][0]
	sb.carb_top = sb.pad.z + STUDE_FOUR_HIGH
	sb.four_model = STUDE_FOUR_MODEL
	sb.two_high = STUDE_TWO_HIGH
	sb.four_nut = STUDE_FOUR_NUT
	sb.two_nut = STUDE_TWO_NUT
	sb.cleaners = STUDE_CLEANERS
	sb.cleaner_r = STUDE_CLEANER_R
	sb.twin_cleaner_r = STUDE_TWIN_CLEANER_R
	sb.dist = STUDE_DIST
	sb.tower_r = STUDE_TOWER_R
	sb.tower_top = STUDE_TOWER_TOP
	sb.clamp_bolt = STUDE_CLAMP_BOLT
	sb.plug_x = STUDE_PLUG_X
	sb.plug_exit = STUDE_PLUG_EXIT
	sb.plug_dir = STUDE_PLUG_DIR
	# The coil lead: up out of the cap's middle and back to the firewall.
	var cap := Vector3(STUDE_DIST.x, STUDE_DIST.y, STUDE_CAP_MIDDLE_TOP)
	sb.wall_coil = STUDE_COIL
	sb.coil_lead = [STUDE_COIL, STUDE_COIL + Vector3(-0.4, 0.1, 1.0), Vector3(20.0, -2.4, 15.2), cap + Vector3(1.6, -0.2, 1.3), cap + Vector3(0.1, 0.0, 0.6), cap]
	sb.coil_on_intake = false
	sb.wire_back = STUDE_WIRE_BACK
	sb.wire_leave = Vector3(STUDE_WIRE_BACK, STUDE_WIRE_LEAVE.x, STUDE_WIRE_LEAVE.y)
	sb.wire_crown = STUDE_WIRE_CROWN
	sb.wire_over = STUDE_WIRE_OVER
	sb.wire_run = STUDE_WIRE_RUN
	if model == STUDE_232:
		# Between the cover and the generator.
		sb.wire_run = STUDE_WIRE_RUN_232
		sb.boot_leans = [0.0]
		sb.boot_corner = STUDE_BOOT_CORNER
		sb.boots_always = true
	sb.intake_bolt_x = STUDE_INTAKE_BOLT_X
	sb.intake_bolt = STUDE_INTAKE_BOLT
	sb.intake_normal = STUDE_INTAKE_NORMAL
	sb.head_bolt_x = STUDE_HEAD_BOLT_X
	sb.head_bolt = STUDE_HEAD_BOLT
	sb.head_normal = STUDE_HEAD_NORMAL
	sb.mount = STUDE_MOUNT
	sb.mount_dir = STUDE_MOUNT_DIR
	sb.cam = STUDE_CAM
	sb.cover_x = STUDE_COVER_X
	sb.seal_x = STUDE_SEAL_X
	sb.belt_x = STUDE_BELT_X
	sb.pulley_r = STUDE_PULLEY_R
	sb.headers = {STUDE_CAST_HEADERS: STUDE_R4}
	if model == STUDE_R4:
		sb.headers["log"] = STUDE_289
	sb.outlets = STUDE_OUTLETS
	sb.exhaust_run = STUDE_EXHAUST_RUN
	sb.nodes_covers = _STUDE_NODES_COVERS
	sb.valve_gear = STUDE_VALVE_GEAR
	sb.cover_bolt_x = STUDE_COVER_BOLT_X
	sb.cover_bolt = STUDE_COVER_BOLT
	sb.cover_normal = STUDE_COVER_NORMAL
	# The 232's covers have four bolts each: the outer two are turned.
	sb.cover_bolts_turned = [0, 1]
	if model == STUDE_232:
		sb.cover_bolts_turned = [0, 3]
	sb.cover_half = STUDE_COVER_HALF
	sb.cover_seat = STUDE_COVER_SEAT
	sb.nodes_heads = _STUDE_NODES_HEADS
	sb.nodes_cover_right = _STUDE_NODES_COVER_RIGHT
	sb.nodes_cover_left = _STUDE_NODES_COVER_LEFT
	sb.nodes_intake = _STUDE_NODES_INTAKE
	sb.nodes_linkage = ["linkage"]
	sb.nodes_stock_linkage = ["linkage", "pcv_hose"]
	return sb


## Where things are on an inline six's model: inches from the block's middle, +X back, +Y
## right, +Z up from the crank's height, the crank `crank_y` toward the right of the model's
## middle line; `point()` turns one into engine units with the crank on the axis. The model
## carries the stock parts: the head with its cover, plugs and thermostat housing, the
## intake, the one-barrel, its air cleaner, the distributor, the coil and wires, and the
## exhaust manifold; the headers, the finned cover and the other intakes are models of
## their own. Both sixes have their manifolds on the left.
class SixLayout:
	extends RefCounted
	var family: String
	var model: String
	var crank_y: float = 0.0
	var bores_x: Array[float]
	## The stock carburetor's pad, its air horn's top, and the stock air cleaner's top.
	var pad: Vector3
	var carb_top: float
	var cleaner_top: float
	## The pads of intakes whose pads are not the stock one's, by style.
	var style_pads: Dictionary = {}
	## How far an intake of a style stands out on its bolts past the stock one's.
	var style_lift: Dictionary = {}
	## Where a four-barrel comes from (a model of an intake with one on its pad, which is
	## `four_pad`), its air horn's top, and its open-element cleaner's wing nut's top.
	var four_model: String = ""
	var four_pad: Vector3
	var four_top: float
	var four_cleaner_top: float
	## A four-barrel's hold-down nuts from its pad: two corners of its base flange's studs.
	var four_nut: Vector3
	## The cleaners over two carburetors, how big round.
	var twin_cleaner_r: float = 1.8
	var cover_x: float
	var belt_x: float
	var pulley_r: float
	## The back of the flywheel housing, where the transmission starts.
	var block_back: float
	## The camshaft lies on the deck over the pushrod holes once the head is off: its front
	## end (the back is the same, mirrored along the engine), and the deck's way up.
	var cam: Vector3
	var cam_up: Vector3 = Vector3.UP
	var dist_axis: Vector3
	var dist_bolt: Vector3
	var head_bolts: Array[Vector3]
	var head_bolt_dir: Vector3 = Vector3(0.0, 0.0, 1.0)
	var intake_bolts: Array[Vector3]
	var intake_bolt_dir: Vector3 = Vector3(0.0, 0.0, 1.0)
	var mounts: Array[Vector3]
	## Under the car: each manifold style's outlets, and the manifold's run along the head.
	var outlets: Dictionary = {}
	var exhaust_run: Vector3
	var nodes_heads: Array[String]
	## A valve cover that is a part of its own (`GameState.SLOT_COVERS`): its nodes, the model
	## of what is under it, the models of its styles, the two bolts on it that the hood screen
	## turns (on the head; `cover_bolts_finned` where the styles with models of their own have
	## them elsewhere) and what the models call those, and how high the stock one's seat and
	## the others' are over the head. None on a six whose cover is on its head.
	var nodes_covers: Array[String] = []
	var valve_gear: String = ""
	var covers: Dictionary = {}
	var cover_bolts: Array[Vector3] = []
	var cover_bolts_finned: Array[Vector3] = []
	var cover_bolts_turned: Array[String] = []
	var cover_bolt_dir: Vector3 = Vector3(0.0, 0.0, 1.0)
	var cover_seat: float
	var cover_seat_finned: float
	var nodes_intake: Array[String] = ["intake_manifold"]
	var nodes_carb: Array[String] = ["carburetor", "carb_throat"]
	var nodes_cleaner: Array[String] = ["air_cleaner"]
	var nodes_distributor: Array[String] = ["distributor", "vacuum_advance"]
	var nodes_wires: Array[String] = ["plug_wire", "coil"]
	var nodes_front: Array[String] = ["belt", "generator", "pulley_generator", "pulley_pump", "fan_"]
	## The crank's own pulley and snout, which the built balancer stands in for, and the
	## exhaust, which goes on with the head.
	var nodes_balancer: Array[String] = ["pulley_crank", "crank_snout"]
	var nodes_exhaust: Array[String] = ["exhaust"]

	## A point of the model in inches as engine units.
	func point(p: Vector3) -> Vector3:
		return Vector3(p.x * FH_IN, (p.y - crank_y) * FH_IN, p.z * FH_IN + CRANK_Z)

	## The model of `part`, a valve cover of its own. Empty for the stock one, in the engine's.
	func cover_model(part: Dictionary) -> String:
		return str(part.get("model", covers.get(str(part.get("style", "")), "")))

	## Where the bolts of `part`, a valve cover of its own, seat.
	func cover_bolt_seats(part: Dictionary) -> Array[Vector3]:
		var own := not cover_model(part).is_empty()
		var out: Array[Vector3] = []
		for p in cover_bolts_finned if own and not cover_bolts_finned.is_empty() else cover_bolts:
			out.append(p + cover_bolt_dir * (cover_seat_finned if own else cover_seat))
		return out

	## Everything the long block leaves to the other parts' rigs.
	func nodes_off_block() -> Array[String]:
		var out: Array[String] = []
		for nodes: Array[String] in [nodes_heads, nodes_covers, nodes_intake, nodes_carb, nodes_cleaner, nodes_distributor, nodes_wires, nodes_front, nodes_balancer, nodes_exhaust]:
			out.append_array(nodes)
		return out


## The Chevy Stovebolt (216 and 235), as tools/make_235.py builds its model; its crank sits
## half an inch toward the manifold side.
const STOVEBOLT_FAMILY := "chevy-stovebolt"
const STOVEBOLT_MODEL := "res://assets/parts/engine-chevy-235.glb"
## The Chrysler slant six (170, 198 and 225), as tools/make_slant6.py builds its model:
## the block leaned 30 degrees to the right, the manifolds on the left under the head.
const SLANT_FAMILY := "chrysler-slant6"
const SLANT_MODEL := "res://assets/parts/engine-slant6.glb"
const _SLANT_LEAN := deg_to_rad(30.0)

static var _sixes: Dictionary = {}


## The layout of `engine`'s model when it is an inline six drawn from its own model, else null.
static func six_of(engine: Dictionary) -> SixLayout:
	var family := GameState.engine_family(engine)
	if family != STOVEBOLT_FAMILY and family != SLANT_FAMILY:
		return null
	if not _sixes.has(family):
		_sixes[family] = _stovebolt_layout() if family == STOVEBOLT_FAMILY else _slant_layout()
	return _sixes[family]


static func _stovebolt_layout() -> SixLayout:
	var six := SixLayout.new()
	six.family = STOVEBOLT_FAMILY
	six.model = STOVEBOLT_MODEL
	six.crank_y = -0.5
	six.bores_x = [-9.6, -5.76, -1.92, 1.92, 5.76, 9.6]
	six.pad = Vector3(-1.0, -6.85, 12.4)
	six.carb_top = 15.45
	six.cleaner_top = 23.9
	six.style_pads = {"stovebolt-2x1": [Vector3(-4.2, -6.85, 13.1), Vector3(4.2, -6.85, 13.1)]}
	six.style_lift = {"stovebolt-2x1": 0.1}
	six.cover_x = -12.8
	six.belt_x = -14.15
	six.pulley_r = 2.25
	six.block_back = 13.6
	six.cam = Vector3(-11.2, 2.0, 10.65)
	six.dist_axis = Vector3(0.0, 0.326, 0.946)
	six.dist_bolt = Vector3(-1.0, 4.92, 6.3)
	# Under the valve cover at the ends of the row beside the pushrods, where the gear's model
	# has washers and no bolt heads.
	six.head_bolts = [Vector3(-11.05, 2.14, 12.98), Vector3(11.05, 2.14, 12.98)]
	six.intake_bolts = [Vector3(-7.0, -6.65, 12.4), Vector3(7.0, -6.65, 12.4)]
	six.mounts = [Vector3(-11.4, 4.9, 0.6), Vector3(-11.4, -4.9, 0.6)]
	# The stock manifold's one outlet under the carburetor, the split headers' two.
	six.outlets = {
		"log": [Vector3(-1.0, -5.85, 6.6)],
		"split": [Vector3(-2.85, -7.55, 5.35), Vector3(1.2, -7.9, 5.75)],
	}
	six.exhaust_run = Vector3(10.5, -4.6, 9.4)
	six.nodes_heads = ["cylinder_head", "spark_plug", "water_outlet"]
	# The stock cover's nuts are on its middle, the finned one's on its pads, nearer the plugs.
	six.nodes_covers = ["valve_cover", "valve_bolt"]
	six.valve_gear = "res://assets/parts/chevy-235-valve-gear.glb"
	six.covers = {"finned": "res://assets/parts/chevy-235-valve-cover-finned.glb"}
	six.cover_bolts = [Vector3(-6.0, 0.51, 13.0), Vector3(6.0, 0.51, 13.0)]
	six.cover_bolts_finned = [Vector3(-5.76, 1.08, 13.0), Vector3(5.76, 1.08, 13.0)]
	six.cover_bolts_turned = [
		"valve_cover_nut_0", "valve_cover_nut_1", "valve_cover_nut_dome_0", "valve_cover_nut_dome_1",
		"valve_cover_washer_0", "valve_cover_washer_1", "valve_bolt_0", "valve_bolt_1",
	]
	six.cover_seat = 4.69
	six.cover_seat_finned = 4.0
	return six


## The slant six's numbers are make_slant6.py's, its bank's points (x, a, h) turned 30
## degrees into the car: the head's deck 10.68 in up the bank, the intake ports 2.7 in
## over it and the exhausts 1.15 in, both on the manifold face 3.55 in left of the bores.
static func _slant_layout() -> SixLayout:
	var six := SixLayout.new()
	six.family = SLANT_FAMILY
	six.model = SLANT_MODEL
	six.bores_x = [-10.0, -6.0, -2.0, 2.0, 6.0, 10.0]
	six.pad = Vector3(0.0, -7.65, 15.2)
	six.carb_top = 18.5
	six.cleaner_top = 22.3
	# The dual one-barrel's pads out from ports 2 and 5; the four-barrel's one out from the
	# middle; the long-ram's out on its plenum.
	six.style_pads = {
		"slant-2x1": [Vector3(-5.2, -4.4, 15.1), Vector3(5.2, -4.4, 15.1)],
		"slant-4bbl": [Vector3(0.0, -3.6, 15.4)],
		"slant-longram": [Vector3(0.0, -16.0, 15.9)],
	}
	six.four_model = "res://assets/parts/slant6-intake-longram.glb"
	six.four_pad = Vector3(0.0, -16.0, 15.9)
	six.four_top = 18.55
	six.four_cleaner_top = 22.0
	six.four_nut = Vector3(2.4, 2.15, 0.5)
	six.twin_cleaner_r = 3.0
	six.cover_x = -13.2
	six.belt_x = -14.4
	six.pulley_r = 3.1
	six.block_back = 14.1
	six.cam = Vector3(-11.0, 7.22, 8.51)
	six.cam_up = Vector3(0.0, sin(_SLANT_LEAN), cos(_SLANT_LEAN))
	six.dist_axis = Vector3(0.0, 0.805, 0.594)
	six.dist_bolt = Vector3(-1.3, 6.9, 1.9)
	# Under the valve cover on the plug side between cylinders 1 and 2 and 5 and 6, where the
	# model's bolt heads are (1.75 in out from the bores, 3.3 in over the deck).
	six.head_bolts = [Vector3(-8.0, 8.506, 11.232), Vector3(8.0, 8.506, 11.232)]
	six.head_bolt_dir = six.cam_up
	six.intake_bolts = [Vector3(-7.2, 3.31, 13.54), Vector3(7.2, 3.31, 13.54)]
	six.intake_bolt_dir = Vector3(0.0, -cos(_SLANT_LEAN), sin(_SLANT_LEAN))
	six.mounts = [Vector3(-11.4, 4.47, -0.85), Vector3(-11.4, -2.97, 3.45)]
	# The stock manifold's outlet down under the plenum, the headers' collectors either
	# side of the middle, out of the bank's lower side.
	six.outlets = {
		"log": [Vector3(0.0, -7.65, 6.3)],
		"split": [Vector3(-1.4, -7.1, 2.0), Vector3(2.8, -7.9, 1.4)],
	}
	six.exhaust_run = Vector3(11.0, -2.4, 9.7)
	six.nodes_heads = ["cylinder_head", "spark_plug", "water_outlet", "head_bolts"]
	# The cover's rail is 14.38 in up the bank; its bolts on the plug side, 2.78 in out.
	six.nodes_covers = ["valve_cover", "valve_bolt"]
	six.valve_gear = "res://assets/parts/slant6-valve-gear.glb"
	six.covers = {"finned": "res://assets/parts/slant6-valve-cover-finned.glb"}
	six.cover_bolts = [Vector3(-10.1, 9.598, 11.063), Vector3(10.1, 9.598, 11.063)]
	six.cover_bolts_turned = ["valve_bolt_4", "valve_bolt_7"]
	six.cover_bolt_dir = six.cam_up
	six.cover_seat = 0.1
	six.cover_seat_finned = 0.34
	return six


## The numbers of a flat-four drawn from its own model (the VW 1600), in millimeters with
## the crank on the axis, as tools/make_vw.py has them. The model's -X end is its pulley,
## which in a Beetle is the back of the car, and its +Y the car's left: seen from the
## pulley it sits as the other engines do seen from their fronts, so the parts, the bolts
## and the hood screen treat it alike. Each side's nodes end in `left` or `right`; Head_1
## is the left one (+Y).
class FlatLayout:
	extends RefCounted
	const MM := 0.001 / ENGINE_SCALE
	var family: String
	var model: String
	## The one carburetor's pad with the stock intake, and its air horn's and cleaner's tops.
	var pad: Vector3
	var carb_top: float
	var cleaner_top: float
	## The one carburetor's hold-down nuts from its pad, rear one first.
	var carb_nuts: Array[Vector3]
	## Intakes with a carburetor on each side, by style.
	var twins: Dictionary[String, FlatTwin] = {}
	var belt_x: float
	## The crank pulley's front rim and radius: the timing mark is on it.
	var pulley_front: float
	var pulley_r: float
	## The transaxle's flange.
	var block_back: float
	## The camshaft lies along the right cylinders once the head and its tin are off.
	var cam_from: Vector3
	var cam_length: float
	var dist_axis: Vector3
	var dist_bolt: Vector3
	## The left side's; the right's are the same, moved by its bank's offset.
	var head_bolts: Array[Vector3]
	var intake_bolt: Vector3
	var intake_dir: Vector3
	var right_shift: float
	var mounts: Array[Vector3]
	var nodes_heads: Array[String] = ["cylinder_head", "spark_plug", "cooling_tin"]
	var nodes_covers: Array[String] = ["valve_cover"]
	var nodes_barrels: Array[String] = ["engine_block_cylinder"]
	var nodes_pistons: Array[String] = ["cylinder_bores", "piston"]
	var nodes_intake: Array[String] = ["intake_manifold"]
	var nodes_carb: Array[String] = ["carburetor", "carb_throat", "fuel_line", "velocity_stack"]
	var nodes_cleaner: Array[String] = ["air_cleaner"]
	var nodes_distributor: Array[String] = ["distributor"]
	var nodes_wires: Array[String] = ["plug_wire"]
	## The shroud, the fan and generator in it, and what hangs on it.
	var nodes_front: Array[String] = ["belt", "generator", "pulley_generator", "pulley_bolts_generator", "cooling_fan", "fan_shroud", "oil_filler_cap", "oil_filler_box", "heater_hoses", "coil"]
	var nodes_balancer: Array[String] = ["pulley_crank", "pulley_bolts_crank"]
	var nodes_exhaust: Array[String] = ["exhaust"]
	## The hoses from the shroud to the stock exhaust's heater boxes, and what closes the
	## shroud's necks with a header on, in the header's model.
	var nodes_heater: Array[String] = ["heater_hoses"]
	var nodes_heater_caps: Array[String] = ["exhaust_caps"]
	## What joins a pair of carburetors, in their intake's model.
	var nodes_linkage: Array[String] = ["linkage", "fuel_tee", "fuel_hoses"]

	## A point of the model in millimeters as engine units.
	func point(p: Vector3) -> Vector3:
		return p * MM + Vector3(0.0, 0.0, CRANK_Z)

	## Everything the long block leaves to the other parts' rigs.
	func nodes_off_block() -> Array[String]:
		var out: Array[String] = []
		for nodes: Array[String] in [nodes_barrels, nodes_pistons, nodes_heads, nodes_covers, nodes_intake, nodes_carb, nodes_cleaner, nodes_distributor, nodes_wires, nodes_front, nodes_balancer, nodes_exhaust]:
			out.append_array(nodes)
		return out


## A flat-four's intake with a carburetor on each side, in millimeters from its pads.
class FlatTwin:
	extends RefCounted
	## Left one first.
	var pads: Array[Vector3]
	## The air horns' and the cleaners' tops.
	var carb_top: float
	var cleaner_top: float
	## How far over its pad a carburetor with a model of its own stands, on its gaskets.
	var seat: float
	## The left one's hold-down nuts, rear one first; the right's are mirrored.
	var nuts: Array[Vector3]
	## The cleaner's nut stands off the middle of its lid.
	var wing: Vector3


const VW_FAMILY := "vw-flat4"
## How far the middle of the flat-four's timing marks leans to the car's left, in degrees.
const FLAT_MARKS_LEAN := 20.0
const VW_MODEL := "res://assets/parts/engine-vw-1600.glb"
## The same engine with the Type 3's flat cooling (`cooling` "flat" in the parts register):
## the fan is on the end of the crank, so the belt and pulley are farther out.
const VW_FLAT_MODEL := "res://assets/parts/engine-vw-1600-pancake.glb"

static var _vw: FlatLayout
static var _vw_flat: FlatLayout


## The layout of `engine`'s model when it is a flat-four, else null.
static func flat_of(engine: Dictionary) -> FlatLayout:
	if GameState.engine_family(engine) != VW_FAMILY:
		return null
	if GameState.flat_cooled(engine):
		if _vw_flat == null:
			_vw_flat = _vw_layout()
			_vw_flat.model = VW_FLAT_MODEL
			_vw_flat.belt_x = -262.0
			_vw_flat.pulley_front = -274.0
			_vw_flat.pulley_r = 84.0
		return _vw_flat
	if _vw == null:
		_vw = _vw_layout()
	return _vw


## The model the stock pieces of a flat-four come from: `engine`'s, or the plain one's when
## it is some other engine.
static func flat_model(engine: Dictionary) -> String:
	var flat := flat_of(engine)
	return flat.model if flat != null else VW_MODEL


static func _vw_layout() -> FlatLayout:
	var vw := FlatLayout.new()
	vw.family = VW_FAMILY
	vw.model = VW_MODEL
	vw.pad = Vector3(-92.0, 24.0, 206.0)
	vw.carb_top = 304.0
	vw.cleaner_top = 377.0
	vw.carb_nuts = [Vector3(-39.0, 0.0, 9.0), Vector3(39.0, 0.0, 9.0)]
	var kadron := FlatTwin.new()
	kadron.pads = [Vector3(40.0, 348.0, 158.0), Vector3(3.0, -348.0, 158.0)]
	kadron.carb_top = 104.0
	kadron.cleaner_top = 171.0
	kadron.nuts = [Vector3(-28.0, -28.0, 35.0), Vector3(28.0, 28.0, 35.0)]
	kadron.wing = Vector3(-27.0, 0.0, 0.0)
	vw.twins["vw-kadron"] = kadron
	# The Webers, from tools/weber.py: their outer screws, one under each barrel.
	var weber := FlatTwin.new()
	weber.pads = [Vector3(40.0, 364.0, 156.0), Vector3(3.0, -364.0, 156.0)]
	weber.seat = 1.5
	weber.carb_top = 183.4
	weber.cleaner_top = 183.4
	weber.nuts = [Vector3(-82.5, 32.0, 12.2), Vector3(82.5, 32.0, 12.2)]
	vw.twins["vw-ida"] = weber
	vw.belt_x = -203.0
	vw.pulley_front = -214.0
	vw.pulley_r = 88.0
	vw.block_back = 168.0
	vw.cam_from = Vector3(-103.0, -150.0, 80.0)
	vw.cam_length = 212.0
	vw.dist_axis = Vector3(0.0, 0.36, 0.933)
	vw.dist_bolt = Vector3(-156.0, 83.6, 103.7)
	# The upper head nuts at the ends, between the tin and the valve cover.
	vw.head_bolts = [Vector3(-58.0, 263.0, 40.0), Vector3(138.0, 263.0, 40.0)]
	vw.intake_bolt = Vector3(2.5, 284.0, 54.4)
	vw.intake_dir = Vector3(0.0, 0.375, 0.927)
	vw.right_shift = -37.0
	# The two upper bolts through the flange into the transaxle.
	vw.mounts = [Vector3(132.0, 99.0, 110.0), Vector3(132.0, -99.0, 110.0)]
	return vw


const _MODEL_DEFAULT := "res://assets/parts/engine-v8-283.glb"
## Nodes of an engine model by part. The long block is everything else, less the front
## drive the assembly builds itself.
const _NODES_HEADS: Array[String] = ["cylinder_head", "valve_cover", "valve_bolt"]
const _NODES_INTAKE: Array[String] = ["intake_manifold"]
const _NODES_CARB: Array[String] = ["carburetor", "carb_throat"]
const _NODES_DISTRIBUTOR: Array[String] = ["distributor"]
const _NODES_FRONT_DRIVE: Array[String] = ["crank_pulley", "upper_pulley", "alternator_pulley", "water_pump_housing", "accessory_bracket"]

## The block's paint as the models carry it, in linear color.
const PAINT := Color(0.41, 0.44, 0.46)
const _ALUMINUM := Color(0.7, 0.7, 0.69)
const _CHROME := Color(0.9, 0.9, 0.92)
const _COVER_SATIN := Color(0.56, 0.56, 0.57)
const _STEEL := Color(0.62, 0.62, 0.63)
const _BLACK := Color(0.03, 0.03, 0.03)
const _RUBBER := Color(0.05, 0.05, 0.05)
const _ZINC := Color(0.66, 0.55, 0.26)
const _CAP_COLORS := {
	"black": Color(0.04, 0.04, 0.04),
	"red": Color(0.55, 0.04, 0.03),
	"blue": Color(0.05, 0.16, 0.5),
}
## The bolts of a carburetor with a model of its own that the hood screen turns, by the
## pattern of its base.
const _CARB_TURNED := {"ida": "carburetor_screw", "ww": "carburetor_nuts_turned"}
const _CARB_FINISHES := {
	"bright": Color(0.8, 0.68, 0.32),
	"silver": Color(0.72, 0.72, 0.7),
}

var frame: Node3D
## Rigs by key. A part that is not on the car has no rig.
var rigs: Dictionary = {}
## Turns about the crank: the mark is on top at 0, clockwise from the front.
var balancer: Node3D
## The crank pulley's radius on the engine as built, in engine units.
var _pulley_r: float = 0.0
## Draw the timing marks: the line on the balancer, and the tab's notches and their
## numbers. Only the tune-up reads them, so other views show the bare balancer and plate;
## set before `build()`.
var timing_marks: bool = false
## Whether valve covers keep the bolts the hood screen turns, which it draws itself.
var all_bolts: bool = false
var _mats: Dictionary = {}
## A rival's engine, shown instead of the car in the garage. Empty slots mean the garage car.
var _spec_on: bool = false
var _spec_engine: Dictionary = {}
var _spec_slots: Dictionary = {}
## The rival's car's own stock air cleaners (car file `air_cleaners`).
var _spec_cleaners: Dictionary = {}
## The end of the tower of the car's own firewall coil and which way its lead leaves it, in
## this node's space, on a car whose bay has one (`set_wall_coil`).
var _own_coil := Vector3.ZERO
var _own_coil_out := Vector3.ZERO


func _init() -> void:
	frame = Node3D.new()
	frame.name = "EngineFrame"
	frame.rotation.x = -PI * 0.5
	frame.scale = Vector3.ONE * ENGINE_SCALE
	add_child(frame)


## Show `engine` with hood `slots` (part dictionaries keyed by slot) instead of the garage car.
func show_spec(engine: Dictionary, slots: Dictionary) -> void:
	_spec_on = true
	_spec_engine = engine
	_spec_slots = slots
	var path := str(GameState.hood_peek.get("car_file", ""))
	_spec_cleaners = CarFile.load_path(path).get("air_cleaners", {}) if not path.is_empty() else {}


## Runs the coil's lead to the car's own coil on its firewall, on an engine that has its coil
## there. Before `build`; both in this node's space.
func set_wall_coil(lead: Vector3, out: Vector3) -> void:
	_own_coil = lead
	_own_coil_out = out


## Whether the engine has its coil on the firewall and not on itself.
func has_wall_coil() -> bool:
	return is_sbc() and not is_six() and not is_flat() and not is_flathead() and _sb().wall_coil != Vector3.ZERO


## A point of the flathead in inches as engine units.
static func fh(p: Vector3) -> Vector3:
	return Vector3(p.x * FH_IN, p.y * FH_IN, p.z * FH_IN + CRANK_Z)


## A point on the flathead's bank `side` (+1 right): `x` along the head from its middle,
## `a` in across the deck from its outer edge, `h` up off the deck, as engine units.
static func fh_head(side: float, x: float, a: float, h: float) -> Vector3:
	var s45 := sqrt(0.5)
	var up := Vector2(side * s45, s45)
	var across := Vector2(-side * s45, s45)
	var p := up * FH_DECK - across * FH_DECK_OUT + across * a + up * h
	return fh(Vector3(x - side * FH_BANK_SHIFT, p.x, p.y))


## Straight up out of a flathead head's deck on bank `side`.
static func fh_head_up(side: float) -> Vector3:
	return Vector3(0.0, side, 1.0).normalized()


## Whether the engine on view is a Ford flathead.
func is_flathead() -> bool:
	return GameState.engine_family(_view_engine()) == FH_FAMILY


## Whether the engine on view is an inline six drawn from its own model (the Stovebolt or
## the slant six).
func is_six() -> bool:
	return _six() != null


## The layout of the six on view, or null.
func _six() -> SixLayout:
	return six_of(_view_engine())


## A point of the six on view in inches as engine units.
func six(p: Vector3) -> Vector3:
	return _six().point(p)


## Whether the engine on view is a flat-four drawn from its own model (the VW).
func is_flat() -> bool:
	return _flat() != null


## The layout of the flat-four on view, or null.
func _flat() -> FlatLayout:
	return flat_of(_view_engine())


## The flat-four's intake on when it has a carburetor on each side, else null.
func _flat_twin() -> FlatTwin:
	return _flat().twins.get(str(_view_part(GameState.SLOT_INTAKE).get("style", "")), null)


## The model of the header on the flat-four, or "" with the stock exhaust or none.
func _flat_header() -> String:
	var path := str(_view_part(GameState.SLOT_MANIFOLD).get("model", ""))
	return path if ResourceLoader.exists(path) else ""


## Whether the engine on view is a small-block drawn from its own model (the Chevy's or
## the Ford's).
func is_sbc() -> bool:
	return _sb() != null


## The layout of the small-block on view, or null.
func _sb() -> SmallBlock:
	return small_block_of(_view_engine())


## Whether the intake on is a blower.
func has_blower() -> bool:
	return is_sbc() and str(_view_part(GameState.SLOT_INTAKE).get("style", "")) == BLOWER


## How far out a line of sight has to come for each unit ahead to clear the crank pulley's
## edge and still see the timing mark's line on the balancer's face: 0 when the pulley is
## behind the balancer or small enough not to be in the way. The flat-four's marks are on the
## pulley itself.
func mark_sight_slope() -> float:
	if is_flat():
		return 0.0
	var face := balancer_x() - 0.198
	var pulley_front := belt_x() - 0.06
	if pulley_front >= face:
		return 0.0
	return maxf(_pulley_r + BELT_OVER - MARK_SEEN_R, 0.0) / (face - pulley_front)


## Where the balancer's back face is along the crank, and the crank pulley's belt line.
func balancer_x() -> float:
	if is_flat():
		# The marks are 0.2 ahead of this: just off the pulley's front rim.
		return _flat().point(Vector3(_flat().pulley_front, 0.0, 0.0)).x + 0.19
	if is_six():
		return fh(Vector3(_six().belt_x, 0.0, 0.0)).x - 0.05
	if is_flathead():
		return fh(Vector3(FH_BELT_X, 0.0, 0.0)).x - 0.05
	return fh(Vector3(_sb().cover_x, 0.0, 0.0)).x if is_sbc() else COVER_X


func belt_x() -> float:
	if is_flat():
		return _flat().point(Vector3(_flat().belt_x, 0.0, 0.0)).x
	if is_six():
		return fh(Vector3(_six().belt_x, 0.0, 0.0)).x
	if is_flathead():
		return fh(Vector3(FH_BELT_X, 0.0, 0.0)).x
	return fh(Vector3(_sb().belt_x, 0.0, 0.0)).x if is_sbc() else BELT_X


func _view_engine() -> Dictionary:
	if _spec_on:
		return _spec_engine
	return GameState.get_equipped_engine()


func _view_part(key: String) -> Dictionary:
	if _spec_on:
		var part: Variant = _spec_slots.get(key, {})
		if part is Dictionary:
			return part
		return {}
	return GameState.slot_part(key)


func _view_fitted(key: String) -> bool:
	if _spec_on:
		if key == GameState.HOOD_ENGINE:
			return not _spec_engine.is_empty()
		return not _view_part(key).is_empty()
	return GameState.is_hood_part_fitted(key)


func _view_wires() -> bool:
	if _spec_on:
		return true
	return GameState.plug_wires


func _view_front() -> bool:
	if _spec_on:
		return true
	return GameState.front_drive


func _view_head_count() -> int:
	return GameState.heads_on(_view_engine())


func _view_carb_slots() -> Array[String]:
	if not _spec_on:
		return GameState.carb_slots()
	var out: Array[String] = []
	var intake := _view_part(GameState.SLOT_INTAKE)
	if intake.is_empty():
		return out
	for i in clampi(int(intake.get("carbs", 1)), 1, GameState.CARB_SLOTS.size()):
		out.append(GameState.CARB_SLOTS[i])
	return out


## Builds every part the active car has.
func build() -> void:
	for key: String in rigs.keys():
		(rigs[key] as Node3D).queue_free()
	rigs.clear()
	balancer = null
	for key in all_keys():
		rebuild(key)


static func all_keys() -> Array[String]:
	var keys: Array[String] = [GameState.HOOD_ENGINE, FRONT]
	keys.append_array(GameState.HOOD_SLOTS)
	keys.append(WIRES)
	return keys


## Builds (or takes away) the rig for one key as the car has it now.
func rebuild(key: String) -> Node3D:
	if rigs.has(key):
		(rigs[key] as Node3D).queue_free()
		rigs.erase(key)
	if not _present(key):
		rebuild_joins(key)
		return null
	var rig := Node3D.new()
	rig.name = "Rig_%s" % key
	frame.add_child(rig)
	rigs[key] = rig
	match key:
		GameState.HOOD_ENGINE:
			_build_engine(rig)
		FRONT:
			_build_front(rig)
		GameState.SLOT_CAM:
			_build_cam(rig, _view_part(key))
		GameState.SLOT_BARRELS:
			_build_flat_barrels(rig, _view_part(key))
		GameState.SLOT_HEADS:
			_build_heads(rig, _view_part(key))
		GameState.SLOT_COVERS:
			if is_flat():
				_build_flat_covers(rig, _view_part(key))
			elif is_six():
				_build_six_cover(rig, _view_part(key))
			else:
				_build_sb_covers(rig, _view_part(key))
		GameState.SLOT_INTAKE:
			_build_intake(rig, _view_part(key))
		GameState.SLOT_DISTRIBUTOR:
			_build_distributor(rig, _view_part(key))
		GameState.SLOT_AIR_CLEANER:
			_build_air_cleaner(rig, _view_part(key))
		WIRES:
			_build_wires(rig)
		_:
			_build_carb(rig, _view_part(key), carb_pad(key))
	rebuild_joins(key)
	return rig


func _present(key: String) -> bool:
	# Only the flat-four's cylinders are apart from the block, and only a few engines'
	# covers from the heads.
	if GameState.FAMILY_ONLY_SLOTS.has(key) and not is_flat() and not (key == GameState.SLOT_COVERS and _covers_apart()):
		return false
	if key == FRONT:
		return _view_fitted(GameState.HOOD_ENGINE) and _view_front()
	if key == WIRES:
		return _view_fitted(GameState.HOOD_ENGINE) and _view_wires() and not _view_part(GameState.SLOT_DISTRIBUTOR).is_empty() and not _view_part(GameState.SLOT_HEADS).is_empty()
	return _view_fitted(key)


## Whether a small-block's or a six's valve covers are a part of their own.
func _covers_apart() -> bool:
	if is_six():
		return not _six().nodes_covers.is_empty()
	return is_sbc() and not _sb().nodes_covers.is_empty()


## Where each bolt of a part goes, in engine units: origin at the hole, +Z out of it.
func bolt_spots(key: String) -> Array[Transform3D]:
	if is_flat():
		return _flat_bolt_spots(key)
	if is_six():
		return _six_bolt_spots(key)
	if is_flathead():
		return _fh_bolt_spots(key)
	if is_sbc():
		return _sb_bolt_spots(key)
	var out: Array[Transform3D] = []
	match key:
		GameState.HOOD_ENGINE:
			for p in MOUNT_BOLTS:
				out.append(Transform3D(Basis.IDENTITY, p))
		GameState.SLOT_HEADS:
			var slope := HEAD_DECK_OUT - HEAD_DECK_IN
			var z := HEAD_DECK_IN.y + slope.y * (HEAD_BOLT_Y - HEAD_DECK_IN.x) / slope.x
			for side in head_sides():
				var normal := Vector3(0.0, -slope.y * side, slope.x).normalized()
				for x: float in [-HEAD_BOLT_X, HEAD_BOLT_X]:
					out.append(Transform3D(_axis_basis(normal), Vector3(x, HEAD_BOLT_Y * side, z)))
		GameState.SLOT_INTAKE:
			for p in INTAKE_BOLTS:
				out.append(Transform3D(Basis.IDENTITY, p))
		GameState.SLOT_DISTRIBUTOR:
			out.append(Transform3D(Basis.IDENTITY, CLAMP_BOLT))
		GameState.SLOT_AIR_CLEANER:
			for slot in _view_carb_slots():
				out.append(Transform3D(Basis.IDENTITY, carb_pad(slot) + Vector3(0.0, 0.0, _cleaner_top())))
		_:
			if GameState.CARB_SLOTS.has(key):
				# Two nuts on opposite corners of the base, front one first.
				var four := int(_view_part(GameState.SLOT_INTAKE).get("barrels", 4)) == 4
				var nut := Vector3(0.25, 0.2, 0.25) if four else Vector3(0.15, 0.21, 0.09)
				for corner: Vector3 in [Vector3(-nut.x, -nut.y, nut.z), nut]:
					out.append(Transform3D(Basis.IDENTITY, carb_pad(key) + corner))
	return out


func _fh_bolt_spots(key: String) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	match key:
		GameState.HOOD_ENGINE:
			for p in FH_MOUNTS:
				out.append(Transform3D(Basis.IDENTITY, fh(p)))
		GameState.SLOT_HEADS:
			var top := float(FH_HEAD_TOP.get(str(_view_part(GameState.SLOT_HEADS).get("finish", "")), FH_HEAD_TOP[""]))
			for side in head_sides():
				for x: float in [-FH_HEAD_BOLT_X, FH_HEAD_BOLT_X]:
					var at := fh_head(side, x, FH_HEAD_INNER - FH_HEAD_BOLT_IN, top)
					out.append(Transform3D(_axis_basis(fh_head_up(side)), at))
		GameState.SLOT_INTAKE:
			var lift := 0.45 if str(_view_part(GameState.SLOT_INTAKE).get("style", "")) == "flathead-3x2" else 0.0
			for p in FH_INTAKE_BOLTS:
				out.append(Transform3D(Basis.IDENTITY, fh(p + Vector3(0.0, 0.0, lift))))
		GameState.SLOT_DISTRIBUTOR:
			out.append(Transform3D(_axis_basis(Vector3(-1.0, 0.0, 0.0)), fh(FH_DIST_BOLT)))
		GameState.SLOT_AIR_CLEANER:
			for slot in _view_carb_slots():
				out.append(Transform3D(Basis.IDENTITY, carb_pad(slot) + Vector3(0.0, 0.0, _cleaner_top())))
		_:
			if GameState.CARB_SLOTS.has(key):
				for corner: Vector3 in [Vector3(-0.15, -0.21, 0.09), Vector3(0.15, 0.21, 0.09)]:
					out.append(Transform3D(Basis.IDENTITY, carb_pad(key) + corner))
	return out


func _six_bolt_spots(key: String) -> Array[Transform3D]:
	var layout := _six()
	var out: Array[Transform3D] = []
	match key:
		GameState.HOOD_ENGINE:
			for p in layout.mounts:
				out.append(Transform3D(Basis.IDENTITY, six(p)))
		GameState.SLOT_HEADS:
			for p in layout.head_bolts:
				out.append(Transform3D(_axis_basis(layout.head_bolt_dir), six(p)))
		GameState.SLOT_COVERS:
			for p in layout.cover_bolt_seats(_view_part(key)):
				out.append(Transform3D(_axis_basis(layout.cover_bolt_dir), six(p)))
		GameState.SLOT_INTAKE:
			var lift := float(layout.style_lift.get(str(_view_part(GameState.SLOT_INTAKE).get("style", "")), 0.0))
			for p in layout.intake_bolts:
				out.append(Transform3D(_axis_basis(layout.intake_bolt_dir), six(p + layout.intake_bolt_dir * lift)))
		GameState.SLOT_DISTRIBUTOR:
			out.append(Transform3D(_axis_basis(layout.dist_axis), six(layout.dist_bolt)))
		GameState.SLOT_AIR_CLEANER:
			for slot in _view_carb_slots():
				out.append(Transform3D(Basis.IDENTITY, carb_pad(slot) + Vector3(0.0, 0.0, _cleaner_top())))
		_:
			if GameState.CARB_SLOTS.has(key):
				# A four-barrel's nuts are on its base flange's corner studs, a one-barrel's
				# on either side of its throat.
				var nut := layout.four_nut if _six_four() and layout.four_nut != Vector3.ZERO else Vector3(1.3, 1.25, 0.3)
				for corner: Vector3 in [Vector3(-nut.x, -nut.y, nut.z), nut]:
					out.append(Transform3D(Basis.IDENTITY, carb_pad(key) + corner * FH_IN))
	return out


func _sb_bolt_spots(key: String) -> Array[Transform3D]:
	var sb := _sb()
	var out: Array[Transform3D] = []
	match key:
		GameState.HOOD_ENGINE:
			for side: float in [1.0, -1.0]:
				var way := Vector3(sb.mount_dir.x, sb.mount_dir.y * side, sb.mount_dir.z)
				var along := sb.mount.x + (side * sb.bank_shift if sb.mount_banked else 0.0)
				out.append(Transform3D(_axis_basis(way), fh(Vector3(along, sb.mount.y * side, sb.mount.z))))
		GameState.SLOT_HEADS:
			var way := sb.intake_normal if sb.head_normal == Vector2.ZERO else sb.head_normal
			for side in head_sides():
				var normal := Vector3(0.0, way.x * side, way.y)
				for x: float in [-sb.head_bolt_x, sb.head_bolt_x]:
					out.append(Transform3D(_axis_basis(normal), fh(Vector3(sb.bank_x(side, x), sb.head_bolt.x * side, sb.head_bolt.y))))
		GameState.SLOT_COVERS:
			var seat := sb.cover_seat_of(_view_part(key))
			for side in head_sides():
				var normal := Vector3(0.0, sb.cover_normal.x * side, sb.cover_normal.y)
				for x: float in [-sb.cover_bolt_x, sb.cover_bolt_x]:
					out.append(Transform3D(_axis_basis(normal), fh(Vector3(sb.bank_x(side, x), sb.cover_bolt.x * side, sb.cover_bolt.y) + normal * seat)))
		GameState.SLOT_INTAKE:
			if has_blower():
				for p in sb.blower_bolts:
					out.append(Transform3D(Basis.IDENTITY, fh(p)))
				return out
			var style := str(_view_part(key).get("style", sb.stock_intake))
			if sb.style_bolts.has(style):
				for p: Vector3 in sb.style_bolts[style]:
					out.append(Transform3D(Basis.IDENTITY, fh(p)))
				return out
			for side: float in [1.0, -1.0]:
				var normal := Vector3(0.0, sb.intake_normal.x * side, sb.intake_normal.y)
				var at := Vector3(sb.bank_x(side, -sb.intake_bolt_x * side), sb.intake_bolt.x * side, sb.intake_bolt.y)
				out.append(Transform3D(_axis_basis(normal), fh(at)))
		GameState.SLOT_DISTRIBUTOR:
			out.append(Transform3D(sb.dist_basis(), fh(sb.clamp_bolt)))
		GameState.SLOT_AIR_CLEANER:
			var own := _sb_own_cleaner()
			if not own.is_empty():
				for p: Vector3 in own["nuts"]:
					out.append(Transform3D(Basis.IDENTITY, fh(p)))
				return out
			for slot in _view_carb_slots():
				out.append(Transform3D(Basis.IDENTITY, carb_pad(slot) + Vector3(0.0, 0.0, _cleaner_top())))
		_:
			if GameState.CARB_SLOTS.has(key):
				var four := int(_view_part(GameState.SLOT_INTAKE).get("barrels", 4)) == 4
				var nut := sb.four_nut * FH_IN if four else Vector3(0.15, 0.21, 0.09)
				if not four and sb.two_nut != Vector3.ZERO:
					nut = sb.two_nut * FH_IN
				var own: Array = sb.style_nuts.get(str(_view_part(GameState.SLOT_INTAKE).get("style", "")), [])
				if not own.is_empty():
					var way := Vector3(1.0, signf(carb_pad(key).y), 1.0)
					for p: Vector3 in own:
						out.append(Transform3D(Basis.IDENTITY, carb_pad(key) + p * way * FH_IN))
					return out
				for corner: Vector3 in [Vector3(-nut.x, -nut.y, nut.z), nut]:
					out.append(Transform3D(Basis.IDENTITY, carb_pad(key) + corner))
	return out


func _flat_bolt_spots(key: String) -> Array[Transform3D]:
	var layout := _flat()
	var out: Array[Transform3D] = []
	match key:
		GameState.HOOD_ENGINE:
			for p in layout.mounts:
				out.append(Transform3D(_axis_basis(Vector3.LEFT), layout.point(p)))
		GameState.SLOT_HEADS:
			for side: float in [1.0, -1.0]:
				for p in layout.head_bolts:
					out.append(Transform3D(_axis_basis(Vector3(0.0, side, 0.0)), layout.point(_flat_side(p, side))))
		GameState.SLOT_INTAKE:
			for side: float in [1.0, -1.0]:
				var dir := layout.intake_dir
				out.append(Transform3D(_axis_basis(Vector3(0.0, dir.y * side, dir.z)), layout.point(_flat_side(layout.intake_bolt, side))))
		GameState.SLOT_DISTRIBUTOR:
			out.append(Transform3D(_axis_basis(layout.dist_axis), layout.point(layout.dist_bolt)))
		GameState.SLOT_AIR_CLEANER:
			var twin := _flat_twin()
			var wing := twin.wing * FlatLayout.MM if twin != null else Vector3.ZERO
			for slot in _view_carb_slots():
				out.append(Transform3D(Basis.IDENTITY, carb_pad(slot) + wing + Vector3(0.0, 0.0, _cleaner_top())))
		_:
			if GameState.CARB_SLOTS.has(key):
				var pad := carb_pad(key)
				var twin := _flat_twin()
				# The studs are mirrored on the right.
				var way := Vector3(1.0, -1.0 if pad.y < 0.0 else 1.0, 1.0)
				for nut: Vector3 in (twin.nuts if twin != null else layout.carb_nuts):
					out.append(Transform3D(Basis.IDENTITY, pad + nut * way * FlatLayout.MM))
	return out


## A point of the flat-four's left side in millimeters, on `side` (+1 left, -1 right).
func _flat_side(p: Vector3, side: float) -> Vector3:
	return p if side > 0.0 else Vector3(p.x + _flat().right_shift, -p.y, p.z)


## The carburetor pads of an intake style on the engine on view, front to back.
func pads_for(style: String) -> Array[Vector3]:
	if is_flat():
		var both: Array[Vector3] = []
		var twin: FlatTwin = _flat().twins.get(style, null)
		var at: Array[Vector3] = [_flat().pad]
		for p in (twin.pads if twin != null else at):
			both.append(_flat().point(p))
		return both
	if is_six():
		var own: Array[Vector3] = []
		for p: Vector3 in _six().style_pads.get(style, [_six().pad]):
			own.append(six(p))
		return own
	if is_sbc():
		var pad := _sb().pad
		if _sb().style_pads.has(style):
			var own: Array[Vector3] = []
			for p: Vector3 in _sb().style_pads[style]:
				own.append(fh(p))
			return own
		match style:
			"highrise":
				return [fh(pad + Vector3(0.0, 0.0, 1.0))]
			"tripower":
				return [fh(Vector3(-5.6, 0.0, pad.z + 0.6)), fh(Vector3(pad.x, 0.0, pad.z + 0.6)), fh(Vector3(4.7, 0.0, pad.z + 0.6))]
			"dualquad":
				return [fh(Vector3(-5.6, 0.0, pad.z + 1.0)), fh(Vector3(2.6, 0.0, pad.z + 1.0))]
		# The stock intake's pad, and the aluminum ones cast to its pattern.
		return [fh(pad)]
	match style:
		"flathead":
			return [fh(Vector3(0.0, 0.0, FH_INTAKE_TOP + 1.8))]
		"flathead-3x2":
			return [fh(Vector3(-5.0, 0.0, FH_INTAKE_TOP + 2.7)), fh(Vector3(0.0, 0.0, FH_INTAKE_TOP + 2.7)), fh(Vector3(5.0, 0.0, FH_INTAKE_TOP + 2.7))]
		"highrise":
			return [Vector3(0.0, 0.0, 1.26)]
		"tripower":
			return [Vector3(-0.58, 0.0, 1.24), Vector3(0.0, 0.0, 1.24), Vector3(0.58, 0.0, 1.24)]
		"dualquad":
			return [Vector3(-0.42, 0.0, 1.3), Vector3(0.42, 0.0, 1.3)]
	return [IRON_PAD]


## The pad a carburetor slot sits on, on the fitted intake.
func carb_pad(slot: String) -> Vector3:
	var pads := pads_for(str(_view_part(GameState.SLOT_INTAKE).get("style", "iron4")))
	return pads[clampi(GameState.CARB_SLOTS.find(slot), 0, pads.size() - 1)]


## Height of a carburetor's air horn above its pad.
func _carb_height() -> float:
	if is_flat():
		var flat := _flat()
		var twin := _flat_twin()
		return (twin.carb_top if twin != null else flat.carb_top - flat.pad.z) * FlatLayout.MM
	var four := int(_view_part(GameState.SLOT_INTAKE).get("barrels", 4)) == 4
	if is_six():
		var layout := _six()
		if four and not layout.four_model.is_empty():
			return (layout.four_top - layout.four_pad.z) * FH_IN
		return (layout.carb_top - layout.pad.z) * FH_IN
	if four and is_sbc():
		return (_sb().carb_top - _sb().pad.z) * FH_IN
	if is_sbc() and _sb().two_high > 0.0:
		return _sb().two_high * FH_IN
	return 0.48 if four else 0.36


## Height of an air cleaner's top above the pad: the stock small-block cleaner's wing nut.
func _cleaner_top() -> float:
	if is_flat():
		var flat := _flat()
		var twin := _flat_twin()
		return (twin.cleaner_top if twin != null else flat.cleaner_top - flat.pad.z) * FlatLayout.MM
	if is_six() and _six_stock_cleaner():
		var layout := _six()
		if _six_four():
			return (layout.four_cleaner_top - layout.four_pad.z) * FH_IN
		return (layout.cleaner_top - layout.pad.z) * FH_IN
	if is_sbc() and _sb().cleaners.is_empty() and _sb_stock_cleaner():
		return (_sb().wingnut_top - _sb().pad.z) * FH_IN
	return _carb_height() + 0.32


## Whether the small-block's own air cleaner is the one on: the stock cleaner on its one
## four-barrel, or on the Hemi its oval one on the stock intake's two.
func _sb_stock_cleaner() -> bool:
	if not _sb().cleaners.is_empty():
		return not _sb_own_cleaner().is_empty()
	if str(_view_part(GameState.SLOT_AIR_CLEANER).get("style", "stock")) != "stock" or int(_view_part(GameState.SLOT_INTAKE).get("barrels", 4)) != 4:
		return false
	var sb := _sb()
	if sb.cleaner_carbs > 1:
		# A cleaner over several carburetors fits only the intake it came on.
		return str(_view_part(GameState.SLOT_INTAKE).get("style", sb.stock_intake)) == sb.stock_intake and _view_carb_slots().size() == sb.cleaner_carbs
	return _view_carb_slots().size() <= 1


## The stock air cleaner of the intake on, on an engine whose intakes have one each
## (`SmallBlock.cleaners`); empty with another cleaner on. A car with one of its own for that
## intake (car file `air_cleaners`) has that, and its `model`.
func _sb_own_cleaner() -> Dictionary:
	if str(_view_part(GameState.SLOT_AIR_CLEANER).get("style", "stock")) != "stock":
		return {}
	var intake := str(_view_part(GameState.SLOT_INTAKE).get("style", _sb().stock_intake))
	var of_car: Dictionary = _spec_cleaners if _spec_on else GameState.car_spec.get("air_cleaners", {})
	if of_car.has(intake):
		return {"nuts": [of_car[intake]["nut"]], "model": of_car[intake]["model"]}
	return _sb().cleaners.get(intake, {})


## Whether the six's own cleaner is the one on: the stock cleaner on its one carburetor (on
## a four-barrel, the one from the model the four-barrel comes from).
func _six_stock_cleaner() -> bool:
	if str(_view_part(GameState.SLOT_AIR_CLEANER).get("style", "stock")) != "stock" or _view_carb_slots().size() > 1:
		return false
	return not _six_four() or not _six().four_model.is_empty()


## Whether the six's intake on takes four-barrels.
func _six_four() -> bool:
	return int(_view_part(GameState.SLOT_INTAKE).get("barrels", 1)) == 4


## The balancer's turn that puts its mark at `degrees` of timing on the tab.
static func mark_angle(degrees: float) -> float:
	return deg_to_rad(TAB_ZERO_DEG - degrees * TAB_ARC_PER_DEG)


## The same on the engine on view: the flat-four's marks are up at the top of its pulley,
## where a VW's notch lines up with the seam of the case and the muffler is not in the way.
func mark_turn(degrees: float) -> float:
	return mark_angle(degrees) - mark_angle(10.0) - deg_to_rad(FLAT_MARKS_LEAN) if is_flat() else mark_angle(degrees)


# --- Engine and front drive ------------------------------------------------------


func _build_engine(rig: Node3D) -> void:
	if is_flat():
		_build_flat_block(rig)
		return
	if is_six():
		_build_six_block(rig)
		return
	if is_flathead():
		_build_flathead_block(rig)
		return
	if is_sbc():
		_build_sbc_block(rig)
		return
	var leave: Array[String] = []
	for nodes: Array[String] in [_NODES_HEADS, _NODES_INTAKE, _NODES_CARB, _NODES_DISTRIBUTOR, _NODES_FRONT_DRIVE]:
		leave.append_array(nodes)
	_add_model_nodes(rig, leave, false)
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var rubber := _mat("rubber", _RUBBER, 0.0, 0.85)
	var paint := _paint()
	# The boss in the valley behind the intake that the distributor stands in.
	_box(rig, Vector3(0.5, 0.2, DISTRIBUTOR_BASE.z - 0.7), Vector3((DISTRIBUTOR_BASE.x + CLAMP_BOLT.x) * 0.5, 0.0, (DISTRIBUTOR_BASE.z + 0.7) * 0.5), paint)
	# Mount ears off the block's front corners, on rubber mounts below.
	for p in MOUNT_BOLTS:
		_box(rig, Vector3(0.18, 0.2, 0.06), Vector3(p.x + 0.02, p.y, p.z - 0.03), steel)
		_box(rig, Vector3(0.14, 0.16, 0.12), Vector3(p.x, p.y, p.z - 0.12), rubber)
	_build_balancer(rig, 0.3)
	# Water pump above the crank. Its pulley is the front drive's.
	_cyl_x(rig, 0.17, 0.3, COVER_X, paint, 24, PUMP_CENTER.x, PUMP_CENTER.y)
	_cyl_x(rig, 0.06, 0.06, COVER_X - 0.3, steel, 12, PUMP_CENTER.x, PUMP_CENTER.y)


## The belt and what it drives: on a flathead its model's belt, generator, fan and
## pulleys; on the others the water pump pulley, the alternator on its bracket, and the belt.
func _build_front(rig: Node3D) -> void:
	if is_flat():
		var flat := _flat()
		var header := _flat_header()
		_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return _begins_any(n, flat.nodes_front) and n != "coil_lead" and (header.is_empty() or not _begins_any(n, flat.nodes_heater)))
		if not header.is_empty():
			_add_model_filtered(rig, header, func(n: String) -> bool: return _begins_any(n, flat.nodes_heater_caps))
		return
	if is_six():
		_add_model_nodes(rig, _six().nodes_front, true)
		return
	if is_flathead():
		_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return _begins_any(n, _FH_NODES_FRONT))
		return
	if is_sbc():
		# A blower's belt runs across the water pump's shaft, so its fan comes off.
		var fan := not has_blower()
		_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return _begins_any(n, _SB_NODES_FRONT) and (fan or not n.begins_with("fan_")))
		return
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var dark := _mat("dark", Color(0.12, 0.12, 0.12), 0.6, 0.5)
	var rubber := _mat("rubber", _RUBBER, 0.0, 0.85)
	_cyl_x(rig, 0.3, 0.08, BELT_X + 0.04, steel, 36, PUMP_CENTER.x, PUMP_CENTER.y)
	# Alternator on the right, on a bracket off the head.
	_cyl_x(rig, 0.26, 0.48, -1.28, _mat("alternator", Color(0.62, 0.62, 0.6), 0.6, 0.45), 24, ALTERNATOR_CENTER.x, ALTERNATOR_CENTER.y)
	_cyl_x(rig, 0.04, 0.2, -1.76, steel, 10, ALTERNATOR_CENTER.x, ALTERNATOR_CENTER.y)
	_cyl_x(rig, 0.14, 0.08, BELT_X + 0.04, steel, 24, ALTERNATOR_CENTER.x, ALTERNATOR_CENTER.y)
	_box(rig, Vector3(0.04, 0.3, 0.08), Vector3(-1.56, 0.82, 0.62), dark)
	# Fan belt around the three pulleys.
	var hull := PackedVector2Array()
	for c: Array in [[Vector2(0.0, CRANK_Z), 0.3], [PUMP_CENTER, 0.3], [ALTERNATOR_CENTER, 0.14]]:
		for k in 24:
			var a := TAU * float(k) / 24.0
			hull.append((c[0] as Vector2) + Vector2(cos(a), sin(a)) * (float(c[1]) + 0.025))
	hull = Geometry2D.convex_hull(hull)
	var loop := PackedVector3Array()
	for i in hull.size() - 1:
		loop.append(Vector3(BELT_X, hull[i].x, hull[i].y))
	var belt := MeshInstance3D.new()
	belt.mesh = sweep_mesh(loop, 0.035, 6, true)
	belt.material_override = rubber
	rig.add_child(belt)


## The flathead's long block from its model, less the other parts' nodes and its crank
## pulley, with the exhaust the car has on it, mount ears off the front corners and the balancer on the crank.
func _build_flathead_block(rig: Node3D) -> void:
	_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return not _begins_any(n, _FH_NODES_OFF_BLOCK))
	# Its exhaust bolts to the block, the heads being only lids. A rival's parts may list none:
	# theirs is the stock one.
	var manifold := _view_part(GameState.SLOT_MANIFOLD)
	if not manifold.is_empty() or _spec_on:
		_add_model_filtered(rig, _part_model(manifold), func(n: String) -> bool: return n.begins_with("exhaust"))
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var rubber := _mat("rubber", _RUBBER, 0.0, 0.85)
	for p in FH_MOUNTS:
		var at := fh(p)
		_box(rig, Vector3(0.18, 0.2, 0.06), at + Vector3(0.02, 0.0, -0.03), steel)
		_box(rig, Vector3(0.14, 0.16, 0.12), at + Vector3(0.0, 0.0, -0.12), rubber)
	# The crank's snout from the timing cover out to the balancer.
	var cover := fh(Vector3(FH_COVER_X, 0.0, 0.0)).x
	_cyl_x(rig, 0.1, cover - balancer_x(), cover, steel, 16, 0.0, CRANK_Z)
	_build_balancer(rig, FH_PULLEY_R * FH_IN)


## The six's long block from its model, less the other parts' nodes and its crank pulley,
## with mount ears off the front corners and the balancer on the crank.
func _build_six_block(rig: Node3D) -> void:
	var layout := _six()
	_add_model_nodes(rig, layout.nodes_off_block(), false)
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var rubber := _mat("rubber", _RUBBER, 0.0, 0.85)
	for p in layout.mounts:
		var at := six(p)
		_box(rig, Vector3(0.18, 0.2, 0.06), at + Vector3(0.02, 0.0, -0.03), steel)
		_box(rig, Vector3(0.14, 0.16, 0.12), at + Vector3(0.0, 0.0, -0.12), rubber)
	var cover := fh(Vector3(layout.cover_x, 0.0, 0.0)).x
	_cyl_x(rig, 0.1, cover - balancer_x(), cover, steel, 16, 0.0, CRANK_Z)
	_build_balancer(rig, layout.pulley_r * FH_IN)


## The flat-four's long block from its model, less the other parts' nodes, with its exhaust
## as the manifold part has it, and its crank pulley as the balancer: a VW has none, and is
## timed by a notch in the pulley's rim.
func _build_flat_block(rig: Node3D) -> void:
	var layout := _flat()
	_add_model_nodes(rig, layout.nodes_off_block(), false)
	# A rival's parts do not list an exhaust: theirs is on with the heads.
	if not _view_part(GameState.SLOT_MANIFOLD).is_empty() or (_spec_on and _view_fitted(GameState.SLOT_HEADS)):
		_add_model_filtered(rig, _part_model(_view_part(GameState.SLOT_MANIFOLD)), func(n: String) -> bool: return _begins_any(n, layout.nodes_exhaust) and not _begins_any(n, layout.nodes_heater_caps))
	balancer = Node3D.new()
	balancer.name = "Balancer"
	balancer.position = Vector3(0.0, 0.0, CRANK_Z)
	rig.add_child(balancer)
	var pulley := _add_model_nodes(balancer, layout.nodes_balancer, true)
	if pulley != null:
		pulley.position = Vector3(0.0, 0.0, -CRANK_Z)
	if not timing_marks:
		return
	# Black under the light, whose flash would drown a white mark on bright steel.
	if pulley != null:
		for node in pulley.find_children("pulley_crank*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = _mat("pulley_black", Color(0.05, 0.05, 0.05), 0.2, 0.6)
	var white := _mat("mark", Color(0.95, 0.95, 0.9), 0.0, 0.5)
	var front := layout.point(Vector3(layout.pulley_front, 0.0, 0.0)).x
	var mark := _box(balancer, Vector3(0.012, 0.04, 0.07), Vector3(front - 0.004, 0.0, layout.pulley_r * FlatLayout.MM - 0.035), white)
	mark.name = "MarkFace"
	_build_timing_tab(rig)


## Pieces of the flat-four that hang between two parts, put on or off when `key` changes:
## the coil's lead between the distributor and the shroud (with the wires), and the linkage
## and fuel hoses between a pair of carburetors (with the second).
func rebuild_joins(key: String) -> void:
	if is_sbc() and not _sb().nodes_linkage.is_empty() and GameState.CARB_SLOTS.has(key):
		# What joins the carburetors is with the last of them.
		var slots := _view_carb_slots()
		if not slots.is_empty() and key != slots[slots.size() - 1] and rigs.has(slots[slots.size() - 1]):
			rebuild(slots[slots.size() - 1])
		return
	if not is_flat():
		return
	if key == FRONT and rigs.has(WIRES):
		rebuild(WIRES)
	elif key == GameState.SLOT_CARB and rigs.has(GameState.SLOT_CARB_2):
		rebuild(GameState.SLOT_CARB_2)


## The small-block's long block from its model, less the other parts' nodes and its own
## balancer and crank pulley, with the balancer built on the crank (on the Ford standing
## off the timing cover on the crank's snout). Its mount pads are cast on the block's sides.
func _build_sbc_block(rig: Node3D) -> void:
	var sb := _sb()
	_add_model_nodes(rig, sb.nodes_off_block(), false)
	if sb.seal_x > sb.cover_x:
		var seal := fh(Vector3(sb.seal_x, 0.0, 0.0)).x
		_cyl_x(rig, 0.1, seal - balancer_x(), seal, _mat("steel", _STEEL, 0.6, 0.35), 16, 0.0, CRANK_Z)
	_build_balancer(rig, sb.pulley_r * FH_IN)


## Balancer: steel hub, rubber ring, steel rim with the mark across its face, its back at
## `balancer_x()`, and the crank pulley of `pulley_r` on the belt line; and the timing tab.
func _build_balancer(rig: Node3D, pulley_r: float) -> void:
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var dark := _mat("dark", Color(0.12, 0.12, 0.12), 0.6, 0.5)
	var rubber := _mat("rubber", _RUBBER, 0.0, 0.85)
	var white := _mat("mark", Color(0.95, 0.95, 0.9), 0.0, 0.5)
	var bx := balancer_x()
	balancer = Node3D.new()
	balancer.name = "Balancer"
	balancer.position = Vector3(0.0, 0.0, CRANK_Z)
	rig.add_child(balancer)
	_cyl_x(balancer, BALANCER_R, 0.16, bx - 0.01, steel, 40)
	_cyl_x(balancer, BALANCER_R - 0.06, 0.012, bx - 0.17, rubber, 40)
	_cyl_x(balancer, BALANCER_R - 0.08, 0.02, bx - 0.18, steel, 40)
	_cyl_x(balancer, 0.12, 0.14, bx - 0.17, dark, 20)
	# The mark: a white line on the face out to the rim, and on across the rim. Like the
	# tab's marks, only the tune-up shows it.
	if timing_marks:
		var mark_face := _box(balancer, Vector3(0.016, 0.045, 0.12), Vector3(bx - 0.19, 0.0, BALANCER_R - 0.055), white)
		mark_face.name = "MarkFace"
		var mark_rim := _box(balancer, Vector3(0.16, 0.045, 0.012), Vector3(bx - 0.09, 0.0, BALANCER_R + 0.003), white)
		mark_rim.name = "MarkRim"
		# It reaches out over the tab's ticks, ahead of the pointer, so that it shows as well
		# on an engine whose crank pulley leaves little of the balancer's face to be seen.
		var mark_tip := _box(balancer, Vector3(0.008, 0.045, 0.1), Vector3(bx - 0.226, 0.0, BALANCER_R + 0.04), white)
		mark_tip.name = "MarkTip"
	# Crank pulley on the hub, in line with the belt.
	_pulley_r = pulley_r
	var belt := belt_x()
	_cyl_x(balancer, pulley_r, 0.035, belt + 0.04, steel, 36)
	_cyl_x(balancer, pulley_r - 0.06, 0.02, belt + 0.01, steel, 36)
	_cyl_x(balancer, pulley_r, 0.035, belt - 0.025, steel, 36)
	_build_timing_tab(rig)


## Plate over the balancer's rim. When `timing_marks` is set it carries a mark each two
## degrees, 0 to 20 before top dead center and a few after, numbered every ten.
func _build_timing_tab(rig: Node3D) -> void:
	var steel := _mat("tab", Color(0.3, 0.3, 0.3), 0.7, 0.4)
	var white := _mat("mark", Color(0.95, 0.95, 0.9), 0.0, 0.5)
	var x := balancer_x() - 0.2
	if timing_marks:
		for deg in range(-TAB_ATDC_MAX, TAB_BTDC_MAX + 1, 2):
			var a := mark_turn(float(deg))
			var long := deg % 10 == 0
			var span := 0.1 if long else 0.06
			var r := BALANCER_R + 0.02 + span * 0.5
			var tick := _box(rig, Vector3(0.01, 0.014, span), Vector3(x - 0.005, -r * sin(a), CRANK_Z + r * cos(a)), white)
			tick.rotation.x = a
			if long:
				var label := Label3D.new()
				label.text = str(deg)
				label.font_size = 32
				label.pixel_size = 0.0035
				label.outline_size = 0
				label.modulate = Color(0.95, 0.95, 0.9)
				var lr := BALANCER_R + 0.17
				label.transform = Transform3D(Basis(Vector3(0, -1, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)), Vector3(x - 0.01, -lr * sin(a), CRANK_Z + lr * cos(a)))
				rig.add_child(label)
	# The plate itself, a strip of arc behind the marks, on a foot to the cover.
	var steps := 10
	var a0 := mark_turn(float(TAB_BTDC_MAX + 1))
	var a1 := mark_turn(float(-TAB_ATDC_MAX - 1))
	for i in steps:
		var a := lerpf(a0, a1, (float(i) + 0.5) / float(steps))
		var r := BALANCER_R + 0.07
		var seg := _box(rig, Vector3(0.012, (a1 - a0) / float(steps) * r * 1.1, 0.12), Vector3(x + 0.006, -r * sin(a), CRANK_Z + r * cos(a)), steel)
		seg.rotation.x = a
	var foot := mark_turn(8.0)
	_box(rig, Vector3(0.18, 0.06, 0.06), Vector3(x + 0.09, -(BALANCER_R + 0.12) * sin(foot), CRANK_Z + (BALANCER_R + 0.12) * cos(foot)), steel)


# --- Camshaft ----------------------------------------------------------------------


## A shaft with an intake and an exhaust lobe for each cylinder of each bank, turned to
## different angles. A racing cam has taller lobes and is polished.
func _build_cam(rig: Node3D, part: Dictionary) -> void:
	var racing := str(part.get("style", "stock")) == "racing"
	var metal := _mat("cam_racing", _CHROME, 0.9, 0.2) if racing else _mat("steel", _STEEL, 0.6, 0.35)
	var lobe_r := 0.09 if racing else 0.075
	if is_flat():
		_build_flat_cam(rig, metal, lobe_r)
		return
	if is_six():
		_build_six_cam(rig, metal, lobe_r)
		return
	var flathead := is_flathead()
	var sbc := is_sbc()
	var cam_z := fh(FH_CAM).z if flathead else CAM_Z
	var front := fh(FH_CAM).x if flathead else CAM_FRONT_X
	var back := fh(Vector3(FH_CAM.y, 0.0, 0.0)).x if flathead else CAM_BACK_X
	if sbc:
		cam_z = fh(_sb().cam).z
		front = fh(_sb().cam).x
		back = _sb().cam.y * FH_IN
	_cyl_x(rig, 0.045, back - front, back, metal, 12, 0.0, cam_z)
	var bores: Array[float] = []
	for b in (FH_BORES_X if flathead else _sb().bores_x if sbc else BORES_X):
		bores.append(b * FH_IN if flathead or sbc else b)
	var phase := 0.0
	for bore in bores:
		for offset: float in [-0.21, -0.07, 0.07, 0.21]:
			var turned := Node3D.new()
			turned.position = Vector3(bore + offset, 0.0, cam_z)
			turned.rotation.x = phase
			rig.add_child(turned)
			var lobe := _cyl_x(turned, lobe_r, 0.07, 0.035, metal, 16)
			lobe.scale.x = 0.62
			phase += 2.4
	# The retainer plate at the front (the cam has no bolts to turn under the hood).
	var plate := CAM_BOLTS[0]
	if flathead:
		plate = fh(Vector3(FH_CAM.x + 1.0, 0.0, FH_CAM.z)) + Vector3(0.0, 0.0, -0.035)
	elif sbc:
		plate = fh(_sb().cam + Vector3(0.8, 0.0, 0.4))
	_box(rig, Vector3(0.14, 0.36, 0.03), Vector3(plate.x, 0.0, plate.z - 0.015), _mat("steel", _STEEL, 0.6, 0.35))


## The six's cam lying on the deck over the pushrod holes, under where the head sits: a
## lobe for each valve, and its retainer plate at the front with a bolt either side.
func _build_six_cam(rig: Node3D, metal: Material, lobe_r: float) -> void:
	var layout := _six()
	var cam := layout.cam
	var front := six(cam)
	var back := six(Vector3(-cam.x, cam.y, cam.z))
	_cyl_x(rig, 0.045, back.x - front.x, back.x, metal, 12, front.y, front.z)
	var phase := 0.0
	for bx in layout.bores_x:
		for offset: float in [-0.6, 0.6]:
			var turned := Node3D.new()
			turned.position = six(Vector3(bx + offset, cam.y, cam.z))
			turned.rotation.x = phase
			rig.add_child(turned)
			var lobe := _cyl_x(turned, lobe_r, 0.07, 0.035, metal, 16)
			lobe.scale.x = 0.62
			phase += 2.4
	# Flat on the deck, leaned with it on the slant six.
	var plate := _box(rig, Vector3(0.14, 0.36, 0.03), six(Vector3(cam.x + 0.6, cam.y, cam.z) + layout.cam_up * 0.1) - layout.cam_up * 0.015, _mat("steel", _STEEL, 0.6, 0.35))
	plate.rotation.x = -atan2(layout.cam_up.y, layout.cam_up.z)


## The flat-four's cam, short with four lobes (each works a valve on both sides) and its
## gear at the pulley end, lying along the right cylinders under where the head's tin sits.
func _build_flat_cam(rig: Node3D, metal: Material, lobe_r: float) -> void:
	var layout := _flat()
	var from := layout.point(layout.cam_from)
	var length := layout.cam_length * FlatLayout.MM
	_cyl_x(rig, 0.045, length, from.x + length, metal, 12, from.y, from.z)
	_cyl_x(rig, 0.085, 0.06, from.x + 0.09, metal, 28, from.y, from.z)
	for i in 4:
		var turned := Node3D.new()
		turned.position = Vector3(from.x + length * (0.3 + 0.18 * float(i)), from.y, from.z)
		turned.rotation.x = 1.57 * float(i)
		rig.add_child(turned)
		var lobe := _cyl_x(turned, lobe_r, 0.07, 0.035, metal, 16)
		lobe.scale.x = 0.62


# --- Heads -------------------------------------------------------------------------


## The banks the engine has heads on, by side: +1 on the right, -1 on the left. One head
## on an inline engine is the right-hand one.
func head_sides() -> Array[float]:
	var sides: Array[float] = [1.0]
	if _view_head_count() >= 2:
		sides.append(-1.0)
	return sides


## Each head in a node of its own (`Head_1`, `Head_-1`) so the hood screen can tell them
## apart, with its valve cover, or its valve gear where the covers are a part of their own.
## Aluminum heads are left bare.
func _build_heads(rig: Node3D, part: Dictionary) -> void:
	if is_flat():
		_build_flat_heads(rig)
		return
	if is_six():
		_build_six_head(rig, part)
		return
	if is_flathead():
		_build_flathead_heads(rig, part)
		return
	var finish := str(part.get("finish", ""))
	var aluminum := finish == "aluminum"
	var sb := _sb()
	for side in head_sides():
		var bank := "%d" % int(side)
		var head := Node3D.new()
		head.name = "Head_%s" % bank
		rig.add_child(head)
		var nodes: Array[String] = ["cylinder_head_" + bank, "valve_cover_" + bank, "valve_bolt_%s_" % bank]
		if sb != null:
			# The small-block's covers, bolts and plugs are in pieces named by bank (and
			# the Ford's filler and breather by the cover they are on), and the exhaust
			# bolts to the head.
			nodes = []
			for prefix in sb.nodes_heads:
				nodes.append("%s_%s" % [prefix, bank])
			if sb.nodes_covers.is_empty():
				nodes.append_array(sb.nodes_cover_right if side > 0.0 else sb.nodes_cover_left)
			_build_sbc_exhaust(head, side)
			if not sb.valve_gear.is_empty():
				var gear := _add_model_filtered(head, sb.valve_gear, func(n: String) -> bool: return first_number(n) == bank)
				# The bare metal round the gear is the head's.
				var pocket := gear.find_child("cylinder_head_%s_rocker_casting" % bank, true, false) as MeshInstance3D if gear != null else null
				if pocket != null and aluminum:
					pocket.material_override = _mat("aluminum", _ALUMINUM, 0.75, 0.35)
			# Finned covers that come with their heads, in place of the engine's.
			var covers := str(sb.covers.get(finish, "")) if sb.nodes_covers.is_empty() else ""
			if not covers.is_empty() and ResourceLoader.exists(covers):
				var on_cover := func(n: String) -> bool: return _begins_any(n, nodes) and (n.begins_with("valve_") or n.begins_with("oil_filler"))
				_add_model_filtered(head, _model_path(), func(n: String) -> bool: return _begins_any(n, nodes) and not bool(on_cover.call(n)))
				_add_model_filtered(head, covers, on_cover)
				continue
		var model := _add_model_nodes(head, nodes, true)
		if model == null or not aluminum:
			continue
		var casting := model.find_child("cylinder_head_" + bank, true, false) as MeshInstance3D
		if casting != null:
			casting.material_override = _mat("aluminum", _ALUMINUM, 0.75, 0.35)


## The six's head from the engine's model, with its valve gear where the cover is a part of
## its own, or its valve cover from the part's own model when it has one (the finned cover),
## and the exhaust bolted to it as the manifold part has it.
func _build_six_head(rig: Node3D, part: Dictionary) -> void:
	var head := Node3D.new()
	head.name = "Head_1"
	rig.add_child(head)
	var cover := str(part.get("model", ""))
	var nodes := _six().nodes_heads
	if not _six().valve_gear.is_empty():
		_add_model_filtered(head, _six().valve_gear, func(_n: String) -> bool: return true)
	if cover.is_empty() or not ResourceLoader.exists(cover):
		_add_model_nodes(head, nodes, true)
	else:
		_add_model_filtered(head, _model_path(), func(n: String) -> bool: return _begins_any(n, nodes) and not n.begins_with("valve_cover"))
		_add_model_filtered(head, cover, func(n: String) -> bool: return n.begins_with("valve_cover"))
	var manifold := _view_part(GameState.SLOT_MANIFOLD)
	if manifold.is_empty():
		return
	var headers := str(manifold.get("model", ""))
	if headers.is_empty() or not ResourceLoader.exists(headers):
		_add_model_nodes(head, _six().nodes_exhaust, true)
	else:
		_add_model_filtered(head, headers, func(n: String) -> bool: return n.begins_with("exhaust"))


## The six's valve cover with what stands on it, from the part's model or the engine's own,
## less the bolts the hood screen turns.
func _build_six_cover(rig: Node3D, part: Dictionary) -> void:
	var layout := _six()
	var path := layout.cover_model(part)
	if path.is_empty() or not ResourceLoader.exists(path):
		path = _model_path()
	var cover := Node3D.new()
	cover.name = "Cover_1"
	rig.add_child(cover)
	_add_model_filtered(cover, path, func(n: String) -> bool: return _begins_any(n, layout.nodes_covers) and (all_bolts or not layout.cover_bolts_turned.has(n)))
	finish_covers(rig, part)


## The flat-four's cylinders, each side's two in a node of its own, and the pistons in them:
## the engine's, or a big-bore kit's from its own model.
func _build_flat_barrels(rig: Node3D, part: Dictionary) -> void:
	var layout := _flat()
	var path := _part_model(part)
	for side: float in [1.0, -1.0]:
		var pair := Node3D.new()
		pair.name = "Barrels_%d" % int(side)
		rig.add_child(pair)
		var bank := "_left_" if side > 0.0 else "_right_"
		_add_model_filtered(pair, path, func(n: String) -> bool: return _begins_any(n, layout.nodes_barrels) and n.contains(bank))
	var pistons := Node3D.new()
	pistons.name = "Pistons"
	rig.add_child(pistons)
	_add_model_filtered(pistons, path, func(n: String) -> bool: return _begins_any(n, layout.nodes_pistons))


## The flat-four's valve covers, each in a node of its own.
func _build_flat_covers(rig: Node3D, part: Dictionary) -> void:
	var layout := _flat()
	for side: float in [1.0, -1.0]:
		var cover := Node3D.new()
		cover.name = "Cover_%d" % int(side)
		rig.add_child(cover)
		var bank := "_left" if side > 0.0 else "_right"
		_add_model_filtered(cover, _part_model(part), func(n: String) -> bool: return _begins_any(n, layout.nodes_covers) and n.ends_with(bank))
	finish_covers(rig, part)


## The small-block's valve covers, each in a node of its own, from the part's model or the
## engine's own, less the bolts the hood screen turns. The oil filler and the breather go
## with the covers they are on.
func _build_sb_covers(rig: Node3D, part: Dictionary) -> void:
	var sb := _sb()
	var path := sb.cover_model(part)
	if path.is_empty() or not ResourceLoader.exists(path):
		path = _model_path()
	for side in head_sides():
		var cover := Node3D.new()
		cover.name = "Cover_%d" % int(side)
		rig.add_child(cover)
		var nodes: Array[String] = []
		for prefix in sb.nodes_covers:
			nodes.append("%s_%d" % [prefix, int(side)])
		nodes.append_array(sb.nodes_cover_right if side > 0.0 else sb.nodes_cover_left)
		var turned: Array[String] = []
		for i in sb.cover_bolts_turned:
			if not all_bolts:
				turned.append("valve_bolt_%d_%d" % [int(side), i])
		_add_model_filtered(cover, path, func(n: String) -> bool: return _begins_any(n, nodes) and not turned.has(n))
	finish_covers(rig, part)


## Finned covers are black between the fins as modeled; the polished ones are bright all
## over, the satin ones bright with the casting's dull metal between the fins. Chrome ones are
## the stock ones plated, bolts and all but the plugs' seals and the PCV valve; the Power by
## Ford ones keep a black cap and breather.
static func finish_covers(covers: Node3D, part: Dictionary) -> void:
	var finish := str(part.get("finish", ""))
	if finish == "chrome":
		var plate := StandardMaterial3D.new()
		plate.albedo_color = _CHROME
		# Short of a full mirror, or their flat tops are as dark as the bay they reflect.
		plate.metallic = 0.87
		plate.roughness = 0.12
		var plated: Array[String] = ["valve_cover*", "oil_filler*"]
		if str(part.get("style", "")) == "power":
			plated = ["valve_cover_power*"]
		elif GameState.engine_family(part) == STUDE_FAMILY:
			# The band round a Studebaker's filler caps stays blue.
			plated = ["valve_cover*", "oil_filler_top*"]
		plated.append("valve_bolt*")
		for prefix in plated:
			for node in covers.find_children(prefix, "MeshInstance3D", true, false):
				if not node.name.begins_with("valve_cover_well") and not node.name.begins_with("valve_cover_pcv"):
					(node as MeshInstance3D).material_override = plate
		return
	if finish == "satin":
		var dull := StandardMaterial3D.new()
		dull.albedo_color = _COVER_SATIN
		dull.metallic = 0.35
		dull.roughness = 0.6
		for node in covers.find_children("valve_cover_recess*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = dull
		return
	if finish != "polished":
		return
	var bright: Material = null
	for node in covers.find_children("valve_cover_finned*", "MeshInstance3D", true, false):
		bright = (node as MeshInstance3D).get_active_material(0)
	for node in covers.find_children("valve_cover_recess*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).material_override = bright


## The flat-four's heads, each with its valve gear, plugs, pushrod tubes and the tin over
## its cylinders.
func _build_flat_heads(rig: Node3D) -> void:
	var nodes := _flat().nodes_heads
	for side: float in [1.0, -1.0]:
		var head := Node3D.new()
		head.name = "Head_%d" % int(side)
		rig.add_child(head)
		var bank := "_left" if side > 0.0 else "_right"
		_add_model_filtered(head, _model_path(), func(n: String) -> bool: return _begins_any(n, nodes) and n.ends_with(bank))


## The small-block's exhaust on bank `side` as the car's manifold part has it: the cast-iron
## manifold from the engine's model, or the headers' own model; none with no part on.
func _build_sbc_exhaust(head: Node3D, side: float) -> void:
	var manifold := _view_part(GameState.SLOT_MANIFOLD)
	if manifold.is_empty():
		return
	var bank := "%d" % int(side)
	var style := str(manifold.get("style", "log"))
	var path := str(_sb().headers.get(style, ""))
	if path.is_empty() or not ResourceLoader.exists(path):
		# The cast-iron manifold and the bolts holding it to the head.
		_add_model_filtered(head, _model_path(), func(n: String) -> bool: return n.begins_with("exhaust") and first_number(n) == bank)
		return
	# A header node's bank is the first number in its name.
	_add_model_filtered(head, path, func(n: String) -> bool: return n.begins_with("exhaust") and first_number(n) == bank)


## The first part of `node_name` between underscores that is a number, or "".
static func first_number(node_name: String) -> String:
	for bit in node_name.split("_"):
		if bit.is_valid_int():
			return bit
	return ""


## A flathead's heads from the part's own model, or the engine's for the stock ones: each
## bank's nodes (their names end in its side) in a node of its own.
func _build_flathead_heads(rig: Node3D, part: Dictionary) -> void:
	var path := _part_model(part)
	for side in head_sides():
		var bank := "%d" % int(side)
		var head := Node3D.new()
		head.name = "Head_%s" % bank
		rig.add_child(head)
		_add_model_filtered(head, path, func(n: String) -> bool: return _begins_any(n, _FH_NODES_HEADS) and n.get_slice("_", n.get_slice_count("_") - 1) == bank)


# --- Intake ------------------------------------------------------------------------


func _build_intake(rig: Node3D, part: Dictionary) -> void:
	var style := str(part.get("style", "iron4"))
	if is_flat():
		# The Kadrons' intakes bring the plates that close the exhaust's heat riser flanges.
		_add_model_filtered(rig, _part_model(part), func(n: String) -> bool: return n.begins_with("intake_manifold") or n.begins_with("exhaust_hardware_riser"))
		return
	if is_six():
		_add_model_filtered(rig, _part_model(part), func(n: String) -> bool: return n.begins_with("intake_manifold"))
		return
	if is_sbc():
		var sb := _sb()
		var cast := str(sb.intakes.get(style, ""))
		if style == BLOWER and ResourceLoader.exists(cast):
			# The blower's model is all of it: manifold, blower, water outlet and drive.
			var blower := _add_model_filtered(rig, cast, func(_n: String) -> bool: return true)
			if sb.nodes_intake.has("thermostat") and blower != null and blower.find_children("thermostat*", "MeshInstance3D", true, false).is_empty():
				_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return n.begins_with("thermostat"))
			return
		if style == sb.stock_intake:
			# The hood screen draws the bolts it turns itself.
			_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return _begins_any(n, sb.nodes_intake) and (all_bolts or not n.begins_with("intake_bolts_turned")))
		elif not cast.is_empty() and ResourceLoader.exists(cast):
			# An intake of its own cast to the stock one's pattern, under the engine's own
			# thermostat housing where the stock intake carries it (the Hemi's is on its
			# water pump, so stays with the block).
			_add_model_filtered(rig, cast, func(n: String) -> bool: return _begins_any(n, sb.nodes_intake) and (all_bolts or not n.begins_with("intake_bolts_turned")))
			if sb.nodes_intake.has("thermostat"):
				_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return n.begins_with("thermostat"))
		else:
			_build_sbc_intake(rig, style)
		return
	if style == "iron4":
		_add_model_nodes(rig, _NODES_INTAKE, true)
		return
	if style.begins_with("flathead"):
		_add_model_filtered(rig, _part_model(part), func(n: String) -> bool: return n.begins_with("intake_manifold"))
		return
	var metal := _paint() if style == "tripower" else _mat("aluminum", _ALUMINUM, 0.75, 0.35)
	var pads := pads_for(style)
	var front := pads[0].x - 0.36
	var back := pads[pads.size() - 1].x + 0.36
	var top := pads[0].z
	var floor_z := INTAKE_FLOOR
	# Runners from the plenum out to each port on the heads, four a side.
	for side: float in [-1.0, 1.0]:
		for bx in BORES_X:
			var port := Vector3(bx + 0.1 * side, PORT_Y * side, PORT_Z)
			var root := Vector3(clampf(bx * 0.55, front + 0.12, back - 0.12), INTAKE_WIDTH * 0.3 * side, top - 0.14)
			var mid := Vector3((port.x + root.x) * 0.5, (PORT_Y + 0.04) * side, top - 0.02)
			var runner := MeshInstance3D.new()
			runner.mesh = sweep_mesh(_bezier(root, mid, port, 10), 0.075, 10, false)
			runner.material_override = metal
			rig.add_child(runner)
			_box(rig, Vector3(0.22, 0.2, 0.04), port + Vector3(0.0, 0.0, 0.01), metal)
	# Plenum and the pads on top, and the flanges the bolts go through.
	_box(rig, Vector3(back - front, INTAKE_WIDTH, top - floor_z), Vector3((front + back) * 0.5, 0.0, (top + floor_z) * 0.5 - 0.02), metal)
	for pad in pads:
		var size := Vector3(0.5, INTAKE_WIDTH, 0.04) if style != "tripower" else Vector3(0.44, 0.4, 0.04)
		_box(rig, size, pad - Vector3(0.0, 0.0, 0.02), metal)
	if style == "dualquad":
		# Cast fins down the plenum between the carburetors.
		for i in 5:
			_box(rig, Vector3(0.025, INTAKE_WIDTH + 0.04, 0.06), Vector3(lerpf(-0.16, 0.16, float(i) / 4.0), 0.0, top - 0.08), metal)
	for p in INTAKE_BOLTS:
		_box(rig, Vector3(0.18, 0.18, p.z - floor_z), Vector3(p.x, p.y, (p.z + floor_z) * 0.5), metal)
	# Thermostat housing and water neck in front.
	_box(rig, Vector3(0.36, 0.36, top - floor_z), Vector3(front - 0.16, 0.0, (top + floor_z) * 0.5 - 0.02), metal)
	_cyl_z(rig, 0.11, 0.09, 0.14, Vector3(front - 0.2, 0.0, top - 0.02), _mat("steel", _STEEL, 0.6, 0.35), 16)


## An aftermarket intake on the small-block: the floor over the valley on the block's end
## walls, a runner out of each port on the heads' intake faces up into the plenum, the
## plenum and its pads, the distributor's boss behind, and the thermostat housing in front.
func _build_sbc_intake(rig: Node3D, style: String) -> void:
	var sb := _sb()
	var metal := _paint() if style == "tripower" else _mat("aluminum", _ALUMINUM, 0.75, 0.35)
	var pads := pads_for(style)
	var top := pads[0].z
	var half_y := sb.valley_floor.z * FH_IN
	var floor_top := fh(Vector3(0.0, 0.0, sb.valley_floor.y)).z
	var floor_bottom := fh(Vector3(0.0, 0.0, sb.valley_floor.x)).z
	var ends := Vector2(fh(Vector3(-10.5, 0.0, 0.0)).x, fh(Vector3(10.5, 0.0, 0.0)).x)
	_box(rig, Vector3(ends.y - ends.x, half_y * 2.0, floor_top - floor_bottom), Vector3((ends.x + ends.y) * 0.5, 0.0, (floor_top + floor_bottom) * 0.5), metal)
	var front := pads[0].x - 0.3
	var back := pads[pads.size() - 1].x + 0.3
	var width := half_y * 1.4
	var climb := deg_to_rad(sb.port.z)
	for side: float in [-1.0, 1.0]:
		for bx in sb.bores_x:
			var port := fh(Vector3(sb.bank_x(side, bx), sb.port.x * side, sb.port.y))
			var out := Vector3(0.0, -side * cos(climb), sin(climb))
			var rise := port + out * 0.12
			var root := Vector3(clampf(port.x * 0.6, front + 0.1, back - 0.1), width * 0.35 * side, top - 0.12)
			var runner := MeshInstance3D.new()
			runner.mesh = sweep_mesh(_bezier(port, rise + Vector3(0.0, 0.0, 0.12), root, 10), 0.085, 12, false)
			runner.material_override = metal
			rig.add_child(runner)
			# The runner's flange square to it on the head's face.
			var flange := _box(rig, Vector3(0.22, 0.24, 0.04), port, metal)
			flange.basis = _axis_basis(out)
	# Plenum and the pads on top.
	_box(rig, Vector3(back - front, width, top - floor_top), Vector3((front + back) * 0.5, 0.0, (top + floor_top) * 0.5 - 0.02), metal)
	for pad in pads:
		var size := Vector3(0.62, 0.62, 0.04) if style != "tripower" else Vector3(0.46, 0.5, 0.04)
		_box(rig, size, pad - Vector3(0.0, 0.0, 0.02), metal)
	if style == "dualquad":
		# Cast fins across the plenum between the carburetors.
		var mid := (pads[0].x + pads[1].x) * 0.5
		for i in 5:
			_box(rig, Vector3(0.025, width + 0.04, 0.06), Vector3(mid + lerpf(-0.16, 0.16, float(i) / 4.0), 0.0, top - 0.1), metal)
	# The distributor's boss, the bolts' bosses, and the thermostat housing with its neck.
	var boss := fh(Vector3(sb.dist.x, sb.dist.y, 0.0))
	_cyl_z(rig, 0.15, 0.13, fh(Vector3(0.0, 0.0, sb.dist_boss_top)).z - floor_top + 0.01, Vector3(boss.x, boss.y, floor_top - 0.01), metal, 24)
	for spot in _sb_bolt_spots(GameState.SLOT_INTAKE):
		var b := _box(rig, Vector3(0.12, 0.12, 0.04), spot.origin - spot.basis.z * 0.02, metal)
		b.basis = spot.basis
	var stat := fh(Vector3(sb.thermostat.x, sb.thermostat.y, 0.0))
	var stat_top := fh(Vector3(0.0, 0.0, sb.valley_floor.y + 1.6)).z
	_box(rig, Vector3(0.3, 0.32, stat_top - floor_top), Vector3(stat.x, stat.y, (stat_top + floor_top) * 0.5), metal)
	_cyl_z(rig, 0.1, 0.085, 0.16, Vector3(stat.x - 0.04, stat.y, stat_top), _mat("steel", _STEEL, 0.6, 0.35), 20)


# --- Carburetors ---------------------------------------------------------------------


func _build_carb(rig: Node3D, part: Dictionary, pad: Vector3) -> void:
	if is_flat():
		_build_flat_carb(rig, part, pad)
		return
	if is_six() and int(part.get("barrels", 4)) == 1:
		var six_carb := _add_model_nodes(rig, _six().nodes_carb, true)
		if six_carb != null:
			six_carb.position = pad - six(_six().pad)
		return
	if is_six() and int(part.get("barrels", 4)) == 4 and not _six().four_model.is_empty():
		_build_six_four(rig, part, pad)
		return
	if is_sbc() and part.has("model"):
		_build_own_carb(rig, part, pad)
		return
	if int(part.get("barrels", 4)) == 2:
		_build_two_barrel(rig, pad)
		return
	if is_sbc():
		_build_sbc_carb(rig, part, pad)
		return
	var model := _add_model_nodes(rig, _NODES_CARB, true)
	if model == null:
		return
	model.position = pad - IRON_PAD
	var finish: Variant = _CARB_FINISHES.get(str(part.get("finish", "")), null)
	var body := model.find_child("carburetor", true, false) as MeshInstance3D
	if finish is Color and body != null:
		body.material_override = _mat("carb_" + str(part.get("finish", "")), finish, 0.85, 0.3)


## The flat-four's carburetor: the stock one from the engine's model, or the one of a pair
## that stands on `pad`, from their intake's model, or from its own, turned half round on the
## right so its outer side is out there too. What joins the two comes with the intake's model,
## once both are on.
func _build_flat_carb(rig: Node3D, part: Dictionary, pad: Vector3) -> void:
	var layout := _flat()
	var twin := _flat_twin()
	if twin == null and not part.has("model"):
		_add_model_nodes(rig, layout.nodes_carb, true)
		return
	var path := _part_model(_view_part(GameState.SLOT_INTAKE))
	if part.has("model"):
		# The hood screen turns the outer two of its base's screws, and draws those itself.
		var own := _add_model_filtered(rig, _part_model(part), func(n: String) -> bool: return all_bolts or not n.begins_with("carburetor_screw"))
		if own != null:
			own.position = pad + Vector3(0.0, 0.0, (twin.seat if twin != null else 0.0) * FlatLayout.MM)
			own.rotation.z = 0.0 if pad.y > 0.0 else PI
	else:
		var bank := "_left" if pad.y > 0.0 else "_right"
		_add_model_filtered(rig, path, func(n: String) -> bool: return _begins_any(n, layout.nodes_carb) and n.ends_with(bank))
	if pad.y < 0.0 and _view_fitted(GameState.SLOT_CARB):
		_add_model_filtered(rig, path, func(n: String) -> bool: return _begins_any(n, layout.nodes_linkage))


## A carburetor from a model of its own (a Weber), turned half round on the left bank so its
## outer side is out there too. What joins them all comes with the intake's model, once the
## last one is on, and goes with the last pad's.
func _build_own_carb(rig: Node3D, part: Dictionary, pad: Vector3) -> void:
	# The hood screen turns the outer two of its base's screws (a Weber's) or nuts, and draws
	# those itself.
	var turned := str(_CARB_TURNED.get(str(part.get("pattern", "")), "carburetor_screw"))
	var own := _add_model_filtered(rig, _part_model(part), func(n: String) -> bool: return all_bolts or not n.begins_with(turned))
	if own != null:
		own.position = pad
		own.rotation.z = 0.0 if pad.y >= 0.0 else PI
	_add_linkage(rig, pad)


## What joins the carburetors, or runs from the only one, drawn with the one on the last pad
## once they are all on.
func _add_linkage(rig: Node3D, pad: Vector3) -> void:
	var sb := _sb()
	var slots := _view_carb_slots()
	if sb.nodes_linkage.is_empty() or slots.is_empty() or not pad.is_equal_approx(carb_pad(slots[slots.size() - 1])):
		return
	if not slots.all(func(slot: String) -> bool: return _view_fitted(slot)):
		return
	var style := str(_view_part(GameState.SLOT_INTAKE).get("style", ""))
	if style == sb.stock_intake:
		if not sb.nodes_stock_linkage.is_empty():
			_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return _begins_any(n, sb.nodes_stock_linkage))
	elif not str(sb.intakes.get(style, "")).is_empty():
		_add_model_filtered(rig, str(sb.intakes[style]), func(n: String) -> bool: return _begins_any(n, sb.nodes_linkage))


## The small-block's four-barrel from its model, moved onto `pad`; a finish colors its
## body, bowls and air horn.
func _build_sbc_carb(rig: Node3D, part: Dictionary, pad: Vector3) -> void:
	var own := _sb().four_model
	var model := _add_model_filtered(rig, own if not own.is_empty() else _model_path(), func(n: String) -> bool: return _begins_any(n, _SB_NODES_CARB))
	if model == null:
		return
	# A model of its own has its base's middle on the origin.
	model.position = pad - fh(_sb().pad) if own.is_empty() else pad
	if not own.is_empty():
		_add_linkage(rig, pad)
	var finish: Variant = _CARB_FINISHES.get(str(part.get("finish", "")), null)
	if not finish is Color:
		return
	var mat := _mat("carb_" + str(part.get("finish", "")), finish, 0.85, 0.3)
	for node in model.find_children("carburetor*", "MeshInstance3D", true, false):
		if not str(node.name).begins_with("carburetor_bowl_screw"):
			(node as MeshInstance3D).material_override = mat


## A six's four-barrel from the model of the intake it came on, moved onto `pad`; a finish
## colors its body, bowls and air horn.
func _build_six_four(rig: Node3D, part: Dictionary, pad: Vector3) -> void:
	var layout := _six()
	var model := _add_model_filtered(rig, layout.four_model, func(n: String) -> bool: return _begins_any(n, layout.nodes_carb))
	if model == null:
		return
	model.position = pad - six(layout.four_pad)
	var finish: Variant = _CARB_FINISHES.get(str(part.get("finish", "")), null)
	if not finish is Color:
		return
	var mat := _mat("carb_" + str(part.get("finish", "")), finish, 0.85, 0.3)
	for node in model.find_children("carburetor*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).material_override = mat


func _build_two_barrel(rig: Node3D, pad: Vector3) -> void:
	var zinc := _mat("carb", _ZINC, 0.85, 0.35)
	var dark := _mat("black", _BLACK, 0.0, 0.6)
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	_box(rig, Vector3(0.44, 0.52, 0.03), pad + Vector3(0.0, 0.0, 0.015), dark)
	if is_sbc() and _sb().two_nut != Vector3.ZERO:
		# Pads with their studs farther apart: the base's four feet reach out to them.
		var stud := _sb().two_nut * FH_IN
		for turn: float in [1.0, -1.0]:
			var feet := _box(rig, Vector3(0.09, Vector2(stud.x, stud.y).length() * 2.0 + 0.09, stud.z - 0.012), pad + Vector3(0.0, 0.0, (stud.z - 0.012) * 0.5), zinc)
			feet.rotation.z = turn * atan2(stud.x, stud.y)
	_box(rig, Vector3(0.38, 0.5, 0.06), pad + Vector3(0.0, 0.0, 0.06), zinc)
	_box(rig, Vector3(0.3, 0.32, 0.2), pad + Vector3(0.0, 0.0, 0.19), zinc)
	# Float bowl on the front, air horn on top with its two throats.
	_box(rig, Vector3(0.12, 0.28, 0.2), pad + Vector3(-0.2, 0.0, 0.18), zinc)
	_cyl_z(rig, 0.17, 0.17, 0.07, pad + Vector3(0.0, 0.0, 0.29), zinc, 20)
	for y: float in [-0.075, 0.075]:
		_cyl_z(rig, 0.055, 0.055, 0.005, pad + Vector3(0.0, y, 0.36), dark, 14)
	# Throttle shaft and lever.
	_cyl_x(rig, 0.018, 0.4, pad.x - 0.2, steel, 8, pad.y + 0.17, pad.z + 0.21)


# --- Distributor -----------------------------------------------------------------------


func _build_distributor(rig: Node3D, part: Dictionary) -> void:
	if is_flat() and part.has("model"):
		_add_model_filtered(rig, _part_model(part), func(n: String) -> bool: return _begins_any(n, _flat().nodes_distributor))
		return
	var model := _add_model_nodes(rig, _six().nodes_distributor if is_six() else _NODES_DISTRIBUTOR, true)
	if model == null:
		return
	if is_flat() and str(part.get("cap", "black")) == "black":
		# The stock cap is brown Bakelite, as the model has it.
		return
	if is_sbc() and _sb().points_cap_own and str(part.get("cap", "black")) == "black":
		return
	var color: Variant = _CAP_COLORS.get(str(part.get("cap", "black")), _CAP_COLORS["black"])
	var cap_mat := _mat("cap_" + str(part.get("cap", "black")), color, 0.0, 0.35)
	var cap := model.find_child("distributor_cap", true, false) as MeshInstance3D
	if cap != null:
		cap.material_override = cap_mat
	if is_sbc() or is_six() or is_flat():
		# The small-block's, the six's and the flat-four's caps have their towers in their models.
		for node in model.find_children("distributor_cap_*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = cap_mat
		return
	if is_flathead():
		# The flathead's lies forward with its towers round the cap's face.
		for tower in cap_towers():
			_cyl_x(rig, 0.03, 0.08, tower.x + 0.08, cap_mat, 10, tower.y, tower.z)
		return
	# The plug towers round the top of the cap.
	for tower in cap_towers():
		_cyl_z(rig, 0.03, 0.025, 0.08, DISTRIBUTOR_BASE + tower - Vector3(0.0, 0.0, 0.08), cap_mat, 10)
	# Hold-down clamp from the bolt over the distributor's flange.
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var reach := Vector2(DISTRIBUTOR_BASE.x - CLAMP_BOLT.x, DISTRIBUTOR_BASE.y - CLAMP_BOLT.y)
	var clamp := _box(rig, Vector3(reach.length() + 0.08, 0.08, 0.025), Vector3((DISTRIBUTOR_BASE.x + CLAMP_BOLT.x) * 0.5, (DISTRIBUTOR_BASE.y + CLAMP_BOLT.y) * 0.5, CLAMP_BOLT.z), steel)
	clamp.rotation.z = reach.angle()


# --- Air cleaner ---------------------------------------------------------------------


## One cleaner over each carburetor: big round ones over four-barrels, small ones over a
## tri-power's two-barrels. The stock cleaner is painted black over a paper element; the
## chrome one is open around its element.
func _build_air_cleaner(rig: Node3D, part: Dictionary) -> void:
	var chrome := str(part.get("style", "stock")) == "chrome"
	var shell := _mat("chrome", _CHROME, 1.0, 0.12) if chrome else _mat("cleaner", Color(0.05, 0.05, 0.06), 0.4, 0.35)
	var element := _mat("element", Color(0.85, 0.82, 0.7), 0.0, 0.9)
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var slots := _view_carb_slots()
	var pads: Array[Vector3] = []
	for slot in slots:
		pads.append(carb_pad(slot))
	if pads.is_empty():
		pads.append(carb_pad(GameState.SLOT_CARB))
	if is_flat():
		# Stock or chrome, the cleaners are the model's: a bigger one would foul the shroud.
		var path := _part_model(_view_part(GameState.SLOT_INTAKE)) if _flat_twin() != null else _model_path()
		var own := _add_model_filtered(rig, path, func(n: String) -> bool: return _begins_any(n, _flat().nodes_cleaner))
		if own != null and chrome:
			for node in own.find_children("air_cleaner*", "MeshInstance3D", true, false):
				if not str(node.name).contains("element") and not str(node.name).contains("clamp"):
					(node as MeshInstance3D).material_override = shell
		return
	if is_sbc() and _sb_stock_cleaner():
		_build_sbc_cleaner(rig, pads[0])
		return
	if is_six() and _six_stock_cleaner():
		var layout := _six()
		if _six_four():
			# The open-element cleaner off the model the four-barrel comes from.
			var open := _add_model_filtered(rig, layout.four_model, func(n: String) -> bool: return _begins_any(n, layout.nodes_cleaner))
			if open != null:
				open.position = pads[0] - six(layout.four_pad)
			return
		var six_cleaner := _add_model_nodes(rig, layout.nodes_cleaner, true)
		if six_cleaner != null:
			six_cleaner.position = pads[0] - six(layout.pad)
		return
	var r := 0.72
	if pads.size() == 2:
		r = 0.45
	elif pads.size() == 3:
		r = 0.3
	if is_flathead():
		r = 0.5 if pads.size() == 1 else 0.26
	if is_six():
		r = (3.0 if pads.size() == 1 else _six().twin_cleaner_r) * FH_IN
		if pads.size() == 1 and _six_four():
			r = 6.0 * FH_IN
	if is_sbc():
		var radii: Array[float] = [_sb().cleaner_r, _sb().twin_cleaner_r, 2.5]
		r = radii[clampi(pads.size() - 1, 0, 2)] * FH_IN
	var base := _carb_height()
	var h := _cleaner_top() - base
	for pad in pads:
		var at := pad + Vector3(0.0, 0.0, base)
		_cyl_z(rig, r, r, 0.04, at, shell, 40)
		_cyl_z(rig, r * 0.92, r * 0.92, h - 0.07, at + Vector3(0.0, 0.0, 0.04), element, 40)
		if not chrome:
			_cyl_z(rig, r + 0.01, r + 0.01, h * 0.5, at + Vector3(0.0, 0.0, 0.04), shell, 40)
		_cyl_z(rig, r + 0.02, r * 0.9, 0.04, at + Vector3(0.0, 0.0, h - 0.04), shell, 40)
		_cyl_z(rig, r * 0.6, r * 0.5, 0.025, at + Vector3(0.0, 0.0, h - 0.005), shell, 40)
		_cyl_z(rig, 0.02, 0.02, h + 0.02, at, steel, 8)
	# A six's cleaners are too small round for its name.
	if pads.size() == 1 and not is_six():
		var label := Label3D.new()
		var engine := _view_engine()
		label.text = str(engine.get("badge", "%d V8" % GameState.cid_of(engine)))
		label.font_size = 64
		label.pixel_size = 0.004
		label.modulate = Color(0.85, 0.12, 0.08) if not chrome else Color(0.15, 0.15, 0.15)
		label.outline_size = 0
		# Lying on the lid, read from the front of the car.
		label.transform = Transform3D(Basis(Vector3(0, -1, 0), Vector3(1, 0, 0), Vector3(0, 0, 1)), pads[0] + Vector3(-0.46, 0.0, base + h + 0.025))
		rig.add_child(label)


## The small-block's stock 14 inch cleaner from its model, moved onto `pad`, with the
## engine's badge on the lid in front of the wing nut.
func _build_sbc_cleaner(rig: Node3D, pad: Vector3) -> void:
	var own := _sb_own_cleaner()
	if not own.is_empty():
		# The one that goes with the intake, in its model. The hood screen draws the wing nuts.
		var from := str(_sb().intakes.get(str(_view_part(GameState.SLOT_INTAKE).get("style", _sb().stock_intake)), _model_path()))
		_add_model_filtered(rig, str(own.get("model", from)), func(n: String) -> bool: return _begins_any(n, _SB_NODES_CLEANER) and (all_bolts or not n.begins_with("air_cleaner_wingnut")))
		if own.has("badge"):
			_add_badge(rig, fh(own["badge"]))
		return
	var model := _add_model_nodes(rig, _SB_NODES_CLEANER, true)
	if model == null:
		return
	model.position = pad - fh(_sb().pad)
	# The lid is about 3.7 in over the cleaner's base this far out (on the Hemi's oval one,
	# 3.3 in, ahead of the front wing nut).
	_add_badge(rig, pad + (_sb().badge + Vector3(0.0, 0.0, _sb().carb_top - _sb().pad.z)) * FH_IN)


## The engine's badge lying on its air cleaner's lid at `at`, read from the front of the car.
func _add_badge(rig: Node3D, at: Vector3) -> void:
	var label := Label3D.new()
	var engine := _view_engine()
	label.text = str(engine.get("badge", "%d V8" % GameState.cid_of(engine)))
	label.font_size = 64
	label.pixel_size = 0.004
	label.modulate = Color(0.85, 0.12, 0.08)
	label.outline_size = 0
	label.transform = Transform3D(Basis(Vector3(0, -1, 0), Vector3(1, 0, 0), Vector3(0, 0, 1)), at)
	rig.add_child(label)


# --- Plug wires ----------------------------------------------------------------------


## Where each spark plug stands out of its head, as a boot end and the direction it points.
func plug_spots() -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	if is_flathead():
		var seat := float(FH_PLUG_SEAT.get(str(_view_part(GameState.SLOT_HEADS).get("finish", "")), FH_PLUG_SEAT[""]))
		for side: float in [1.0, -1.0]:
			for x in FH_PLUG_X:
				var at := fh_head(side, x, FH_HEAD_INNER - FH_PLUG_IN, seat + 0.35)
				out.append(Transform3D(_axis_basis(fh_head_up(side)), at))
		return out
	if is_sbc():
		var sb := _sb()
		var lift := 0.0
		if sb.plugs_on_covers:
			lift = sb.cover_seat_of(_view_part(GameState.SLOT_COVERS)) - sb.cover_seat
		for side: float in [1.0, -1.0]:
			var up := Vector3(0.0, sb.cover_normal.x * side, sb.cover_normal.y) * lift
			for x in sb.plugs_x(side):
				var dir := sb.plug_way(side, x)
				var exit := Vector3(x, sb.plug_exit.x * side, sb.plug_exit.y)
				out.append(Transform3D(_axis_basis(dir), fh(exit + up + dir * sb.plug_boot)))
		return out
	for side: float in [1.0, -1.0]:
		for i in BORES_X.size():
			var x: float = BORES_X[i] + (0.08 if side > 0.0 else -0.08)
			var dir := Vector3(0.0, side, -0.5).normalized()
			out.append(Transform3D(_axis_basis(dir), Vector3(x, PLUG_Y * side, PLUG_Z)))
	return out


## Wires from the cap's towers to the plugs, each tower to the nearest plug.
func _build_wires(rig: Node3D) -> void:
	var rubber := _mat("wire", Color(0.08, 0.07, 0.07), 0.0, 0.6)
	var boot := _mat("boot", Color(0.75, 0.3, 0.1), 0.0, 0.7)
	if is_flat():
		# The coil is on the fan shroud, so its lead is there only with that on.
		_add_model_nodes(rig, _flat().nodes_wires, true)
		if _view_front():
			_add_model_filtered(rig, _model_path(), func(n: String) -> bool: return n == "coil_lead")
		return
	if is_six():
		# The six's wires and its coil, which hangs off the head, are in its model.
		_add_model_nodes(rig, _six().nodes_wires, true)
		return
	if is_flathead():
		_build_flathead_wires(rig, rubber, boot)
		return
	if is_sbc() and (not _sb().coil_on_intake or str(_view_part(GameState.SLOT_INTAKE).get("style", "iron4")) == "iron4"):
		# The coil and its lead to the cap come off with the wires.
		_add_model_nodes(rig, _SB_NODES_COIL, true)
		var lead := PackedVector3Array()
		for p in _sb().coil_lead:
			lead.append(fh(p))
		if has_wall_coil() and _own_coil != Vector3.ZERO:
			var place := frame.transform.affine_inverse()
			var tip := place * _own_coil
			var cap := lead.slice(lead.size() - 2)
			var out := (place.basis * _own_coil_out).normalized()
			lead = PackedVector3Array([tip, tip + out * 1.2 * FH_IN, (tip + cap[0]) * 0.5 + (out + Vector3.BACK * 1.5) * FH_IN])
			lead.append_array(cap)
		var coil_wire := MeshInstance3D.new()
		coil_wire.mesh = sweep_mesh(_smooth_path(lead, 8), 0.025, 8, false)
		coil_wire.material_override = rubber
		rig.add_child(coil_wire)
		if has_wall_coil() and _own_coil == Vector3.ZERO:
			_build_wall_coil(rig, fh(_sb().wall_coil))
	var plugs := plug_spots()
	var free := plugs.duplicate()
	var base := distributor_base()
	var towers: Array[Vector3] = []
	for t in cap_towers():
		towers.append(base + t)
	# Towers on the right go to the right bank, front ones to the front cylinders.
	towers.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.y > b.y if signf(a.y) != signf(b.y) else a.x < b.x)
	# A leaning cap's towers are matched as if it stood up, then put where they are.
	var lean := _sb().dist_basis() if is_sbc() else Basis.IDENTITY
	for tower in towers:
		var best := 0
		for i in free.size():
			if _wire_cost(tower, free[i].origin, base) < _wire_cost(tower, free[best].origin, base):
				best = i
		var plug: Transform3D = free[best]
		free.remove_at(best)
		var points: PackedVector3Array
		if is_sbc():
			points = _smooth_path(_sb_wire_stops(base + lean * (tower - base), plug, plugs), 8)
			if _boots_turned():
				_add_turned_boot(rig, _boot_corners(plug, plugs), boot)
		else:
			var side := signf(plug.origin.y)
			var out := plug.origin + plug.basis.z * 0.25
			var over := Vector3(plug.origin.x * 0.85 + tower.x * 0.15, side * WIRE_OVER.x, WIRE_OVER.y)
			var down := Vector3(plug.origin.x, side * WIRE_DOWN.x, WIRE_DOWN.y)
			points = _bezier(tower, tower + Vector3(0.0, 0.0, 0.2), over, 8)
			points.append_array(_bezier(over, Vector3(plug.origin.x, side * WIRE_BEND.x, WIRE_BEND.y), down, 8).slice(1))
			points.append_array(_bezier(down, out + plug.basis.z * 0.25, out, 6).slice(1))
		var wire := MeshInstance3D.new()
		wire.mesh = sweep_mesh(points, 0.025, 8, false)
		wire.material_override = rubber
		rig.add_child(wire)
		if _boots_turned():
			continue
		var b := MeshInstance3D.new()
		var bm := CylinderMesh.new()
		bm.top_radius = 0.04
		bm.bottom_radius = 0.036
		bm.height = 0.25
		b.mesh = bm
		b.material_override = boot
		b.transform = Transform3D(plug.basis * Basis(Vector3.RIGHT, PI * 0.5), plug.origin + plug.basis.z * 0.125)
		rig.add_child(b)


## A coil in its clamp on the firewall, its tower's top at `top`.
func _build_wall_coil(rig: Node3D, top: Vector3) -> void:
	var steel := _mat("steel", _STEEL, 0.6, 0.35)
	var black := _mat("black", _BLACK, 0.0, 0.6)
	var inch := FH_IN
	_cyl_z(rig, 0.62 * inch, 0.42 * inch, 1.0 * inch, top - Vector3(0.0, 0.0, 1.0) * inch, black, 20)
	_cyl_z(rig, 1.08 * inch, 1.0 * inch, 0.35 * inch, top - Vector3(0.0, 0.0, 1.3) * inch, black, 24)
	_cyl_z(rig, 1.08 * inch, 1.08 * inch, 4.4 * inch, top - Vector3(0.0, 0.0, 5.7) * inch, _mat("coil", Color(0.05, 0.05, 0.055), 0.5, 0.35), 28)
	_cyl_z(rig, 1.14 * inch, 1.14 * inch, 0.9 * inch, top - Vector3(0.0, 0.0, 3.9) * inch, steel, 28)
	_box(rig, Vector3(0.12, 2.6, 0.9) * inch, top + Vector3(1.12, 0.0, -3.45) * inch, steel)
	for side: float in [-1.0, 1.0]:
		_cyl_z(rig, 0.12 * inch, 0.12 * inch, 0.4 * inch, top + Vector3(-0.1, 0.78 * side, -1.0) * inch, steel, 10)


## Whether the plugs have right-angle boots: with headers on, on an engine that has them.
func _boots_turned() -> bool:
	if not is_sbc() or _sb().boot_leans.is_empty():
		return false
	if _sb().boots_always:
		return true
	var path := str(_sb().headers.get(str(_view_part(GameState.SLOT_MANIFOLD).get("style", "")), ""))
	return not path.is_empty() and ResourceLoader.exists(path)


## A right-angle boot on `plug`, one of `plugs`: its start over the plug, its corner, and the
## end the wire comes out of.
func _boot_corners(plug: Transform3D, plugs: Array[Transform3D]) -> PackedVector3Array:
	var leans := _sb().boot_leans
	var lean := deg_to_rad(leans[plugs.find(plug) % leans.size()])
	var corner := plug.origin + plug.basis.z * _sb().boot_corner * FH_IN
	var up := Vector3(sin(lean), 0.05 * signf(plug.origin.y), cos(lean)).normalized()
	return PackedVector3Array([plug.origin, corner, corner + up * BOOT_LEG * FH_IN])


## Draws a boot through `corners` (`_boot_corners()`): a barrel each way from its elbow.
func _add_turned_boot(rig: Node3D, corners: PackedVector3Array, mat: Material) -> void:
	for i in 2:
		var barrel := MeshInstance3D.new()
		var mesh := CylinderMesh.new()
		mesh.top_radius = 0.04 if i == 0 else 0.036
		mesh.bottom_radius = 0.04
		mesh.height = corners[i].distance_to(corners[i + 1])
		mesh.radial_segments = 16
		mesh.rings = 0
		barrel.mesh = mesh
		barrel.material_override = mat
		var way := corners[i].direction_to(corners[i + 1])
		barrel.transform = Transform3D(_axis_basis(way) * Basis(Vector3.RIGHT, PI * 0.5), (corners[i] + corners[i + 1]) * 0.5)
		rig.add_child(barrel)
	var elbow := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 0.04
	ball.height = 0.08
	ball.radial_segments = 16
	ball.rings = 8
	elbow.mesh = ball
	elbow.material_override = mat
	elbow.position = corners[1]
	rig.add_child(elbow)


## Where a small-block's wire passes, from its tower to its plug's boot: up out of the
## tower, out sideways past the air cleaner (behind it on the Chevy, whose distributor is
## at the back; ahead of it on the Ford), along the valve cover sagging a little between,
## over the exhaust and hanging down to come into the boot along the plug. Each bank's
## wires lie side by side: the one to the plug nearest the distributor outermost, so none
## cross as they leave the run.
func _sb_wire_stops(tower: Vector3, plug: Transform3D, plugs: Array[Transform3D]) -> PackedVector3Array:
	var sb := _sb()
	if sb.wire_back > 0.0:
		return _back_wire_stops(tower, plug, plugs)
	var side := signf(plug.origin.y)
	var leave_x := fh(sb.wire_leave).x
	var lane := 0.0
	for other in plugs:
		if signf(other.origin.y) == side and absf(other.origin.x - leave_x) > absf(plug.origin.x - leave_x):
			lane += 1.0
	var x := plug.origin.x / FH_IN
	var toward := signf(leave_x - plug.origin.x)
	var out := plug.origin + plug.basis.z * 0.25
	var stops := PackedVector3Array([tower, tower + sb.dist_axis.normalized() * sb.wire_rise * FH_IN])
	if sb.wire_cross != Vector3.ZERO and side != signf(sb.dist_axis.y):
		stops.append(fh(sb.wire_cross + Vector3(-0.12 * lane, 0.0, 0.3 * lane)))
	var leave := fh(Vector3(sb.wire_leave.x, side * (sb.wire_leave.y + 0.3 * lane), sb.wire_leave.z - 0.15 * lane))
	var over_x := x + (0.6 if sb.wire_turn <= 0.0 else 0.0) * toward
	var bend_x := x + 0.3 * toward
	if sb.wire_inside > 0.0:
		var middle := sb.bank_x(side, 0.0)
		over_x = clampf(over_x, middle - sb.wire_inside, middle + sb.wire_inside)
		bend_x = clampf(bend_x, middle - sb.wire_inside - 0.6, middle + sb.wire_inside + 0.6)
	for cap: Vector3 in sb.wire_caps.get(str(_view_part(GameState.SLOT_COVERS).get("style", "")), []):
		if cap.x == side and absf(over_x - cap.y) < cap.z:
			over_x = cap.y + cap.z * (1.0 if over_x > cap.y else -1.0)
	var corners := PackedVector3Array()
	if _boots_turned():
		corners = _boot_corners(plug, plugs)
		over_x = corners[2].x / FH_IN + corners[1].direction_to(corners[2]).x * BOOT_WIRE_LEAD
	var clear := Vector2.ZERO
	if sb.wire_finned > 0.0 and not sb.cover_model(_view_part(GameState.SLOT_COVERS)).is_empty():
		clear = sb.cover_normal * sb.wire_finned
	var over := fh(Vector3(over_x, side * (sb.wire_over.x + clear.x + 0.3 * lane), sb.wire_over.y + clear.y - 0.1 * lane))
	stops.append(leave)
	if sb.wire_turn > 0.0:
		var turn := Vector3(over.x + sb.wire_turn * toward * FH_IN, leave.y, leave.z)
		if absf(leave.x - turn.x) > 3.0 * FH_IN:
			stops.append(Vector3((leave.x + turn.x) * 0.5, leave.y, leave.z - 0.1 * FH_IN))
		if absf(leave.x - turn.x) > FH_IN:
			stops.append(turn)
		stops.append(Vector3(over.x + 0.3 * sb.wire_turn * toward * FH_IN, side * sb.wire_crown.x * FH_IN, fh(Vector3(0.0, 0.0, sb.wire_crown.y)).z))
	elif absf(leave.x - over.x) > 4.0 * FH_IN:
		stops.append((leave + over) * 0.5 - Vector3(0.0, 0.0, 0.35 * FH_IN))
	stops.append(over)
	if not corners.is_empty():
		# Down between the tubes, over the cover's edge and past the headers' flange.
		var pull := over + Vector3(0.0, side * BOOT_WIRE_OUT.x, BOOT_WIRE_OUT.y) * FH_IN
		var into := corners[2] + corners[1].direction_to(corners[2]) * BOOT_WIRE_IN * FH_IN
		for t: float in [0.25, 0.5, 0.75, 1.0]:
			stops.append(over.bezier_interpolate(pull, into, corners[2], t))
		return stops
	var drops: Array = sb.wire_drops.get(str(_view_part(GameState.SLOT_MANIFOLD).get("style", "")), [])
	if not drops.is_empty():
		var drop: Array = drops[plugs.find(plug)]
		var past := Vector2(float(drop[0]), float(drop[1])) + sb.wire_drops_out
		var under := Vector2(float(drop[2]), float(drop[3])) + sb.wire_drops_out
		var back := float(drop[5])
		stops.append(fh(Vector3(bend_x + 0.5 * back, side * past.x, past.y)))
		stops.append(fh(Vector3(x + 0.1 * toward + back, side * under.x, under.y)))
		stops.append(out + plug.basis.z * float(drop[4]) * FH_IN + Vector3(0.3 * back * FH_IN, 0.0, 0.0))
		stops.append(out)
		return stops
	stops.append(fh(Vector3(bend_x, side * (sb.wire_bend.x + 0.15 * lane), sb.wire_bend.y)))
	if sb.wire_under != Vector2.ZERO:
		stops.append(fh(Vector3(x + 0.1 * toward, side * sb.wire_under.x, sb.wire_under.y)))
	# Hanging straight down outside the exhaust, curving in to meet the boot a little above
	# its line, so it never dips below the boot and hooks back up.
	stops.append(out + plug.basis.z * 0.9 * FH_IN + Vector3(0.0, 0.0, sb.wire_drop * FH_IN))
	stops.append(out)
	return stops


## The same for wires that go over the back end of their valve cover side by side and forward
## outside it, one over another: the back plug's crosses last and turns straight down to it,
## the front plug's crosses first and runs forward on top.
func _back_wire_stops(tower: Vector3, plug: Transform3D, plugs: Array[Transform3D]) -> PackedVector3Array:
	var sb := _sb()
	var side := signf(plug.origin.y)
	var ahead := 0.0
	for other in plugs:
		if signf(other.origin.y) == side and other.origin.x > plug.origin.x:
			ahead += 1.0
	var x := plug.origin.x / FH_IN
	var cross := sb.bank_x(side, sb.wire_back + 0.46 * (3.0 - ahead))
	var rise := tower + Vector3(0.0, 0.0, sb.wire_rise * FH_IN)
	var stops := PackedVector3Array([tower, rise])
	# Over the crown and the shoulder, and off the cover's widest place.
	for p: Vector2 in [Vector2(sb.wire_leave.y, sb.wire_leave.z), sb.wire_crown, sb.wire_over, sb.wire_over + Vector2(0.65, -1.4)]:
		stops.append(fh(Vector3(cross, side * p.x, p.y)))
	if ahead > 0.0:
		var run := sb.wire_run + Vector2(0.265, 0.45) * (ahead - 1.0)
		stops.append(fh(Vector3(cross - 1.3, side * (run.x + 0.05), run.y)))
		if cross - x > 5.0:
			stops.append(fh(Vector3((cross + x) * 0.5, side * run.x, run.y)))
		stops.append(fh(Vector3(x + 1.0, side * run.x, run.y)))
	else:
		# Under the others' run.
		stops.append(fh(Vector3(cross - 0.2, side * (sb.wire_run.x + 0.6), sb.wire_run.y)))
		stops.append(fh(Vector3(x + 0.9, side * (sb.wire_run.x + 0.3), sb.wire_run.y - 0.65)))
	if _boots_turned():
		var corners := _boot_corners(plug, plugs)
		stops.append(corners[2] + (corners[1].direction_to(corners[2]) * 0.8 + Vector3(0.1, -0.2 * side, 0.0)) * FH_IN)
		stops.append(corners[2])
		return stops
	var out := plug.origin + plug.basis.z * 0.25
	stops.append(out + plug.basis.z * 0.7 * FH_IN + Vector3(0.1, 0.0, 0.75) * FH_IN)
	stops.append(out)
	return stops


## A smooth curve through `stops` (centripetal Catmull-Rom), `steps` points a span, so a
## wire bends gently through each place it passes instead of kinking there.
static func _smooth_path(stops: PackedVector3Array, steps: int) -> PackedVector3Array:
	var n := stops.size()
	var out := PackedVector3Array()
	for i in n - 1:
		var p0 := stops[i - 1] if i > 0 else stops[0] * 2.0 - stops[1]
		var p1 := stops[i]
		var p2 := stops[i + 1]
		var p3 := stops[i + 2] if i + 2 < n else stops[n - 1] * 2.0 - stops[n - 2]
		var t1 := sqrt(maxf(p0.distance_to(p1), 1e-4))
		var t2 := t1 + sqrt(maxf(p1.distance_to(p2), 1e-4))
		var t3 := t2 + sqrt(maxf(p2.distance_to(p3), 1e-4))
		for k in steps:
			var t := lerpf(t1, t2, float(k) / float(steps))
			var a1 := p0 * ((t1 - t) / t1) + p1 * (t / t1)
			var a2 := p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
			var a3 := p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
			var b1 := a1 * ((t2 - t) / t2) + a2 * (t / t2)
			var b2 := a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
			out.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
	out.append(stops[n - 1])
	return out


## The flathead's wires: forward out of the cap's face, up over the front of each head,
## back along its inner edge, and down onto the plugs. The towers on the right of the cap
## go to the right bank, front to back from the top.
func _build_flathead_wires(rig: Node3D, rubber: Material, boot: Material) -> void:
	var plugs := plug_spots()
	var towers := cap_towers()
	var centre := fh(FH_CAP)
	towers.sort_custom(func(a: Vector3, b: Vector3) -> bool: return atan2(a.z - centre.z, a.y - centre.y) < atan2(b.z - centre.z, b.y - centre.y))
	var right: Array[Vector3] = []
	var left: Array[Vector3] = []
	for t in towers:
		(right if t.y >= centre.y else left).append(t)
	for side: float in [1.0, -1.0]:
		var own := right if side > 0.0 else left
		var bank: Array[Transform3D] = []
		for p in plugs:
			if signf(p.origin.y) == side:
				bank.append(p)
		for i in mini(own.size(), bank.size()):
			var tower := own[i]
			var plug := bank[i]
			var out := plug.origin + plug.basis.z * 0.25
			var edge_front := fh_head(side, -10.0, FH_WIRE_A, FH_WIRE_H) + Vector3(0.0, 0.0, 0.03 * float(i))
			var edge := fh_head(side, 0.0, FH_WIRE_A, FH_WIRE_H)
			edge.x = plug.origin.x
			var points := _bezier(tower, tower + Vector3(-0.25, 0.0, 0.1), edge_front, 8)
			points.append_array(_bezier(edge_front, (edge_front + edge) * 0.5 + Vector3(0.0, 0.0, 0.04), edge, 6).slice(1))
			points.append_array(_bezier(edge, out + plug.basis.z * 0.2, out, 6).slice(1))
			var wire := MeshInstance3D.new()
			wire.mesh = sweep_mesh(points, 0.025, 8, false)
			wire.material_override = rubber
			rig.add_child(wire)
			var b := MeshInstance3D.new()
			var bm := CylinderMesh.new()
			bm.top_radius = 0.04
			bm.bottom_radius = 0.036
			bm.height = 0.25
			b.mesh = bm
			b.material_override = boot
			b.transform = Transform3D(plug.basis * Basis(Vector3.RIGHT, PI * 0.5), plug.origin + plug.basis.z * 0.125)
			rig.add_child(b)


static func _wire_cost(tower: Vector3, plug: Vector3, base: Vector3) -> float:
	var side_miss := 0.0 if signf(tower.y - base.y) == signf(plug.y) else 2.0
	return absf(plug.x - (tower.x - base.x) * 9.0) + side_miss


## The distributor's base the cap's towers stand on, in engine units.
func distributor_base() -> Vector3:
	return fh(_sb().dist) if is_sbc() else DISTRIBUTOR_BASE


## Tops of the distributor cap's plug towers, from `distributor_base()` (a leaning one's as
## if it stood up, for matching to the plugs: `SmallBlock.dist_basis()` leans them); on a flathead, where they
## stand out of the cap's face, in engine units.
func cap_towers() -> Array[Vector3]:
	var out: Array[Vector3] = []
	if is_flathead():
		var face := fh(FH_CAP)
		for k in 8:
			var a := TAU * (float(k) + 0.5) / 8.0
			var r := FH_CAP_R * 0.65 * FH_IN
			out.append(face + Vector3(-0.08, r * cos(a), r * sin(a)))
		return out
	var ring := _sb().tower_r * FH_IN if is_sbc() else CAP_TOWER_R
	var top := (_sb().tower_top - _sb().dist.z) * FH_IN if is_sbc() else CAP_TOWER_TOP
	for k in 8:
		var a := TAU * (float(k) + 0.5) / 8.0
		out.append(Vector3(ring * cos(a), ring * sin(a), top))
	return out


# --- Mesh helpers --------------------------------------------------------------------


## The fitted engine's model with only the nodes named by `prefixes` in it (`keep`), or
## with those taken out.
func _add_model_nodes(rig: Node3D, prefixes: Array[String], keep: bool) -> Node3D:
	return _add_model_filtered(rig, _model_path(), func(n: String) -> bool: return _begins_any(n, prefixes) == keep)


## The fitted engine's model file.
func _model_path() -> String:
	var path := str(_view_engine().get("model", ""))
	if path.is_empty() or not ResourceLoader.exists(path):
		path = _MODEL_DEFAULT
	return path


## A part's own model file, or the engine's when it has none (the stock parts are in the
## engine's model).
func _part_model(part: Dictionary) -> String:
	var path := str(part.get("model", ""))
	return path if not path.is_empty() and ResourceLoader.exists(path) else _model_path()


## The model at `path` with only the mesh nodes whose names `keep` takes.
func _add_model_filtered(rig: Node3D, path: String, keep: Callable) -> Node3D:
	var packed := load(path) as PackedScene
	if packed == null:
		push_warning("Engine model missing: %s" % path)
		return null
	var model := packed.instantiate() as Node3D
	for node in model.find_children("*", "MeshInstance3D", true, false):
		if not bool(keep.call(str(node.name))):
			node.get_parent().remove_child(node)
			node.free()
	rig.add_child(model)
	return model


static func _begins_any(name: String, prefixes: Array[String]) -> bool:
	for prefix in prefixes:
		if name.begins_with(prefix):
			return true
	return false


func _paint() -> StandardMaterial3D:
	return _mat("paint", PAINT.linear_to_srgb(), 0.65, 0.5)


func _mat(key: String, color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	if _mats.has(key):
		return _mats[key]
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = roughness
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats[key] = mat
	return mat


func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


## A disc or drum along -X: its back face at `x_back`, `length` toward the front.
func _cyl_x(parent: Node3D, radius: float, length: float, x_back: float, mat: Material, sides: int = 24, y: float = 0.0, z: float = 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = sides
	mesh.rings = 1
	mi.mesh = mesh
	mi.material_override = mat
	mi.rotation = Vector3(0.0, 0.0, -PI * 0.5)
	mi.position = Vector3(x_back - length * 0.5, y, z)
	parent.add_child(mi)
	return mi


## A cylinder standing up from `bottom`.
func _cyl_z(parent: Node3D, r_bottom: float, r_top: float, height: float, bottom: Vector3, mat: Material, sides: int = 24) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = r_top
	mesh.bottom_radius = r_bottom
	mesh.height = height
	mesh.radial_segments = sides
	mesh.rings = 1
	mi.mesh = mesh
	mi.material_override = mat
	mi.rotation = Vector3(PI * 0.5, 0.0, 0.0)
	mi.position = bottom + Vector3(0.0, 0.0, height * 0.5)
	parent.add_child(mi)
	return mi


## A basis whose +Z points along `dir`.
static func _axis_basis(dir: Vector3) -> Basis:
	var z := dir.normalized()
	var ref := Vector3.UP if absf(z.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
	var x := ref.cross(z).normalized()
	return Basis(x, z.cross(x), z)


static func _bezier(a: Vector3, c: Vector3, b: Vector3, steps: int) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in steps + 1:
		var t := float(i) / float(steps)
		out.append(a.lerp(c, t).lerp(c.lerp(b, t), t))
	return out


## A round tube of `radius` along `points`, closed into a loop when `closed`.
static func sweep_mesh(points: PackedVector3Array, radius: float, sides: int, closed: bool) -> ArrayMesh:
	var n := points.size()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array[PackedVector3Array] = []
	var normal := Vector3.ZERO
	for i in n:
		var a := points[(i - 1 + n) % n] if closed or i > 0 else points[i]
		var b := points[(i + 1) % n] if closed or i < n - 1 else points[i]
		var t := (b - a).normalized()
		if i == 0:
			var ref := Vector3.UP if absf(t.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
			normal = t.cross(ref).normalized()
		else:
			normal = (normal - t * normal.dot(t)).normalized()
		var binormal := t.cross(normal)
		var ring := PackedVector3Array()
		for k in sides:
			var ang := TAU * float(k) / float(sides)
			ring.append(normal * cos(ang) + binormal * sin(ang))
		rings.append(ring)
	var segments := n if closed else n - 1
	for i in segments:
		var j := (i + 1) % n
		for k in sides:
			var k2 := (k + 1) % sides
			for v: Array in [[i, k], [j, k], [j, k2], [i, k], [j, k2], [i, k2]]:
				var dir: Vector3 = rings[v[0]][v[1]]
				st.set_normal(dir)
				st.add_vertex(points[v[0]] + dir * radius)
	return st.commit()
