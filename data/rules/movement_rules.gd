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
