class_name MovementRules
extends RefCounted

const WALK_SPEED := 5.0
const ACCELERATION := 32.0
const DECELERATION := 42.0
const ROTATION_SPEED := 12.0
const MAX_INPUT_LENGTH := 1.001
# Shared fixed simulation tick (R0, 2026-10-05). Client prediction and the server both step movement at this
# rate and the client sends exactly one MovementInput per tick, so a replayed input reproduces the server's
# step instead of approximating it (the old 60 Hz client vs 30 Hz server vs 20 Hz input mix corrected ~13x/s).
const TICK_RATE := 30
const TICK_INTERVAL := 1.0 / TICK_RATE
# Inputs the server will hold for one player before discarding the oldest (bounds latency; speed is bounded by the
# server stepping at most one input per tick plus repaid starved ticks, server/movement_input_pacer.gd). 2026-10-23:
# 6 -> 16. A server frame that runs several physics ticks before its next network poll (Godot runs up to 8) delivers
# that many inputs at once; with 6 the excess was discarded — steps the client had predicted — and the operator
# snapped back. Every discarded input is a visible correction, so the cap only guards against floods.
const MAX_INPUT_BACKLOG := 16
# Bastion slow (the power of the Bastion chip); shared so client prediction applies the same speed as the server.
const BASTION_SPEED_FACTOR := 0.55
# Operator walk speed (2026-12-26, docs/design/OPERATORS.md §5): one base for every operator, scaled by the worn
# gear's speed_modifier sum and clamped to SPEED_FACTOR_MIN..MAX (4.125–6.325 m/s). Server step and client prediction
# both call walk_speed_for with their own copy of the loadout, so they agree.
const BASE_WALK_SPEED := 5.5
const SPEED_FACTOR_MIN := 0.75
const SPEED_FACTOR_MAX := 1.15
# Speed by stance and water (2026-12-30, docs/COMBAT.md "Movement speed by stance"): data/movement.json (aim and
# backpedal shares) and data/world/water_styles.json wading.slow. PlayerBody.step_input applies them on the server and
# in prediction alike. Data values are clamped to these ranges.
const MOVEMENT_DATA_PATH := "res://data/movement.json"
const STANCE_FACTOR_MIN := 0.3
const DEFAULT_AIM_SPEED_FACTOR := 0.75
const DEFAULT_BACKPEDAL_SPEED_FACTOR := 0.65
const WATER_SLOW_MAX := 0.5
static var _movement_data: Dictionary = {}

static func movement_data() -> Dictionary:
	if _movement_data.is_empty():
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MOVEMENT_DATA_PATH)) if FileAccess.file_exists(MOVEMENT_DATA_PATH) else null
		_movement_data = parsed if parsed is Dictionary else {"_missing": true}
	return _movement_data

## Share of walking speed while the aim is held (MovementInput.aim_stance).
static func aim_speed_factor() -> float:
	return clampf(float(movement_data().get("aim_speed_factor", DEFAULT_AIM_SPEED_FACTOR)), STANCE_FACTOR_MIN, 1.0)

## Share of forward speed walking straight away from the held facing.
static func backpedal_speed_factor() -> float:
	return clampf(float(movement_data().get("backpedal_speed_factor", DEFAULT_BACKPEDAL_SPEED_FACTOR)), STANCE_FACTOR_MIN, 1.0)

## Speed share for walking `direction` (world xz) while the body's facing is held at `facing_yaw` (`held`: the input
## carries an aim / attack facing / interior look) and `aim_stance` (the aim itself is held). Toward the facing 1, a
## side step halfway, straight away the backpedal share: 1 - (1 - backpedal) * (1 - cos angle) / 2, so it never steps.
## Times the aim share while aiming. 1 when the facing is free (the body turns to its travel).
static func stance_speed_factor(direction: Vector2, held: bool, facing_yaw: float, aim_stance: bool) -> float:
	var factor := aim_speed_factor() if aim_stance else 1.0
	if not held or direction.is_zero_approx() or not is_valid_input(direction):
		return factor
	var facing := Vector2(-sin(facing_yaw), -cos(facing_yaw))
	var cosine := clampf(facing.dot(direction.normalized()), -1.0, 1.0)
	return factor * (1.0 - (1.0 - backpedal_speed_factor()) * (1.0 - cosine) * 0.5)

## Speed share wading `depth` metres deep (Wading.query): 1 - slow_max * min(depth / full_depth, 1).
static func water_speed_factor(depth: float, slow_max: float, full_depth: float) -> float:
	if depth <= 0.0 or full_depth <= 0.0:
		return 1.0
	return 1.0 - clampf(slow_max, 0.0, WATER_SLOW_MAX) * clampf(depth / full_depth, 0.0, 1.0)

## The gear factor of these equipment slots ({slot: item id}): clamp(1 + Σ speed_modifier, MIN, MAX).
static func speed_factor_for_slots(slots: Dictionary) -> float:
	var total := 0.0
	for item_id in slots.values():
		var definition := ItemDefinition.load_by_id(str(item_id))
		if definition != null:
			total += definition.speed_modifier()
	return clampf(1.0 + total, SPEED_FACTOR_MIN, SPEED_FACTOR_MAX)

## Walk speed (m/s) of an operator wearing this loadout, with the Bastion slow while braced. Server slow factors
## (mob slows, hideouts) multiply on top, as before.
static func walk_speed_for(loadout: EquipmentLoadout, bastion: bool = false) -> float:
	return walk_speed_for_slots(loadout.slots if loadout != null else {}, bastion)

static func walk_speed_for_slots(slots: Dictionary, bastion: bool = false) -> float:
	return BASE_WALK_SPEED * speed_factor_for_slots(slots) * (BASTION_SPEED_FACTOR if bastion else 1.0)

## Shared validation for client intent. Server simulation remains authoritative.
static func is_valid_input(direction: Vector2) -> bool:
	return (
		is_finite(direction.x)
		and is_finite(direction.y)
		and direction.length_squared() <= MAX_INPUT_LENGTH * MAX_INPUT_LENGTH
	)

static func velocity_for(direction: Vector2, walk_speed: float = WALK_SPEED) -> Vector3:
	if not is_valid_input(direction):
		return Vector3.ZERO
	var normalized := direction.normalized()
	return Vector3(normalized.x, 0.0, normalized.y) * maxf(0.0, walk_speed)

static func velocity_after_input(
	current_velocity: Vector3,
	direction: Vector2,
	delta: float,
	acceleration: float = ACCELERATION,
	deceleration: float = DECELERATION,
	walk_speed: float = WALK_SPEED
) -> Vector3:
	if not is_valid_input(direction) or delta <= 0.0:
		return Vector3.ZERO
	var desired := velocity_for(direction, walk_speed)
	var rate := acceleration if not direction.is_zero_approx() else deceleration
	var next_velocity := current_velocity.move_toward(desired, rate * delta)
	next_velocity.y = 0.0
	return next_velocity

static func facing_rotation(direction: Vector2, current_rotation: float) -> float:
	if not is_valid_input(direction) or direction.is_zero_approx():
		return current_rotation
	return atan2(-direction.x, -direction.y)

static func world_direction_from_isometric_input(input_direction: Vector2) -> Vector2:
	if not is_valid_input(input_direction):
		return Vector2.ZERO
	var normalized := input_direction.normalized()
	var diagonal := sqrt(0.5)
	var world_x := (normalized.x + normalized.y) * diagonal
	var world_z := (normalized.y - normalized.x) * diagonal
	return Vector2(world_x, world_z).normalized()
