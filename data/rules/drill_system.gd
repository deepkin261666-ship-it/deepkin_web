class_name DrillSystem
extends RefCounted

const INTERACTION_RADIUS := 2.35
const DRILL_POWER_PER_SECOND := 20.0
const MAX_SIMULATED_DELTA := 1.0 / 15.0
## Drill power (2026-12-27, docs/design/GEOLOGY.md "Drill power"): a material needs drill power
## max(1, floor(hardness / HARDNESS_PER_POWER)) (limonite, hematite, magnetite: 1; Lumenita, relic alloy, Cinder
## Ilmenite: 2). A weaker drill still cuts it, at UNDERPOWERED_FACTOR of the speed (slow, never refused); each point of
## power past the first adds POWER_BONUS_PER_STEP on rock it is strong enough for.
const HARDNESS_PER_POWER := 1.5
const UNDERPOWERED_FACTOR := 0.35
const POWER_BONUS_PER_STEP := 0.25

var _registry: EntityRegistry
var _zones: Dictionary[String, GameZone]
var _active_targets: Dictionary[int, int] = {}
var _fractional_work: Dictionary[int, float] = {}
var _drill_powers: Dictionary[int, float] = {}

func _init(p_registry: EntityRegistry, p_zones: Dictionary[String, GameZone]) -> void:
	_registry = p_registry
	_zones = p_zones

## A drill in the tool slot (any item with drill_power, 2026-10-07) is what lets an operator work drill sites.
static func has_drill_tool(equipment: EquipmentLoadout) -> bool:
	var tool := ItemDefinition.load_by_id(equipment.get_item(EquipmentLoadout.SLOT_TOOL_SPECIAL)) if equipment != null else null
	return tool != null and float(tool.properties.get("drill_power", 0.0)) > 0.0

## The drill power of the tool slot (0 = no drill).
static func drill_power_of(equipment: EquipmentLoadout) -> float:
	var tool := ItemDefinition.load_by_id(equipment.get_item(EquipmentLoadout.SLOT_TOOL_SPECIAL)) if equipment != null else null
	return maxf(0.0, float(tool.properties.get("drill_power", 0.0))) if tool != null else 0.0

## The drill power a material needs for full speed.
static func required_power(material: DrillMaterialDefinition) -> float:
	return maxf(1.0, floorf(material.hardness / HARDNESS_PER_POWER)) if material != null else 1.0

## True when this drill cuts the material at reduced speed.
static func is_underpowered(drill_power: float, material: DrillMaterialDefinition) -> bool:
	return drill_power + 0.001 < required_power(material)

## Speed multiplier of a drill on a material (0 = no drill).
static func speed_factor(drill_power: float, material: DrillMaterialDefinition) -> float:
	if drill_power <= 0.0 or material == null:
		return 0.0
	if is_underpowered(drill_power, material):
		return UNDERPOWERED_FACTOR
	return 1.0 + POWER_BONUS_PER_STEP * maxf(0.0, drill_power - 1.0)

## Seconds a drill of this power needs to break a fresh face of the material (INF without a drill).
static func seconds_to_break(material: DrillMaterialDefinition, drill_power: float) -> float:
	var factor := speed_factor(drill_power, material)
	if factor <= 0.0:
		return INF
	return float(material.durability) / (DRILL_POWER_PER_SECOND * material.drill_effectiveness / material.hardness * factor)

## `drill_power` (2026-12-27): the power of the operator's drill (drill_power_of); the speed follows speed_factor.
func begin_drilling(player_entity_id: int, target_entity_id: int, drill_power: float = 1.0) -> Dictionary:
	var player := _registry.get_entity(player_entity_id)
	var target := _registry.get_entity(target_entity_id)
	if _active_targets.has(player_entity_id):
		return _rejected("already_drilling")
	if (
		player == null
		or _registry.get_entity(player_entity_id) != player
		or player.lifecycle != WorldEntity.Lifecycle.ACTIVE
		or player.state.entity_type != EntityState.TYPE_PLAYER
		or player.health == null
		or player.health.is_dead()
		or not is_instance_valid(player.actor)
	):
		return _rejected("invalid_player")
	if (
		target == null
		or target.lifecycle != WorldEntity.Lifecycle.ACTIVE
		or target.state.entity_type != EntityState.TYPE_WORLD_OBJECT
		or target.drill_material == null
		or target.health == null
		or target.health.is_dead()
		or not is_instance_valid(target.actor)
	):
		return _rejected("invalid_target")
	if player.state.zone_id != target.state.zone_id or not _zones.has(player.state.zone_id):
		return _rejected("wrong_zone")
	var zone: GameZone = _zones[player.state.zone_id]
	if not zone.entity_ids.has(player_entity_id) or not zone.entity_ids.has(target_entity_id):
		return _rejected("wrong_zone")
	if _horizontal_distance_squared(player.actor.global_position, target.state.position) > INTERACTION_RADIUS * INTERACTION_RADIUS:
		return _rejected("out_of_range")
	_active_targets[player_entity_id] = target_entity_id
	_fractional_work[player_entity_id] = 0.0
	_drill_powers[player_entity_id] = drill_power
	player.state.target_entity_id = target_entity_id
	return {"accepted": true, "target_entity_id": target_entity_id, "reason": ""}

func stop_drilling(player_entity_id: int) -> int:
	var target_entity_id: int = _active_targets.get(player_entity_id, 0)
	_active_targets.erase(player_entity_id)
	_fractional_work.erase(player_entity_id)
	_drill_powers.erase(player_entity_id)
	var player := _registry.get_entity(player_entity_id)
	if player != null:
		player.state.target_entity_id = 0
	return target_entity_id

func cancel_player(player_entity_id: int) -> int:
	return stop_drilling(player_entity_id)

func active_target_for(player_entity_id: int) -> int:
	return int(_active_targets.get(player_entity_id, 0))

func advance(delta: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	if not is_finite(delta) or delta <= 0.0:
		return events
	var step_delta := minf(delta, MAX_SIMULATED_DELTA)
	for player_entity_id in _active_targets.keys():
		var target_entity_id: int = _active_targets[player_entity_id]
		var player := _registry.get_entity(player_entity_id)
		var target := _registry.get_entity(target_entity_id)
		if not _is_still_valid(player_entity_id, target_entity_id, player, target):
			stop_drilling(player_entity_id)
			events.append({"player_entity_id": player_entity_id, "target_entity_id": target_entity_id, "status": DrillUpdate.Status.INTERRUPTED, "discovery_id": ""})
			continue
		var material: DrillMaterialDefinition = target.drill_material
		var damage_budget := float(_fractional_work.get(player_entity_id, 0.0)) + (
			step_delta * DRILL_POWER_PER_SECOND * material.drill_effectiveness / material.hardness
			* speed_factor(float(_drill_powers.get(player_entity_id, 1.0)), material)
		)
		var whole_damage := int(floor(damage_budget))
		_fractional_work[player_entity_id] = damage_budget - float(whole_damage)
		if whole_damage > 0:
			target.health.apply_damage(whole_damage)
			target.sync_combat_state()
		if target.health.is_dead():
			var discovery_id := target.breakthrough_discovery_id
			stop_drilling(player_entity_id)
			events.append({"player_entity_id": player_entity_id, "target_entity_id": target_entity_id, "status": DrillUpdate.Status.BREAKTHROUGH, "discovery_id": discovery_id})
	return events

func _is_still_valid(
	player_entity_id: int,
	target_entity_id: int,
	player: WorldEntity,
	target: WorldEntity
) -> bool:
	if (
		player == null
		or player.lifecycle != WorldEntity.Lifecycle.ACTIVE
		or player.health == null
		or player.health.is_dead()
		or not is_instance_valid(player.actor)
		or target == null
		or _registry.get_entity(target_entity_id) != target
		or target.lifecycle != WorldEntity.Lifecycle.ACTIVE
		or target.state.entity_type != EntityState.TYPE_WORLD_OBJECT
		or target.drill_material == null
		or target.health == null
		or target.health.is_dead()
		or not is_instance_valid(target.actor)
		or player.state.zone_id != target.state.zone_id
		or not _zones.has(player.state.zone_id)
	):
		return false
	var zone: GameZone = _zones[player.state.zone_id]
	if not zone.entity_ids.has(player_entity_id) or not zone.entity_ids.has(target_entity_id):
		return false
	return _horizontal_distance_squared(player.actor.global_position, target.state.position) <= INTERACTION_RADIUS * INTERACTION_RADIUS

func _horizontal_distance_squared(first: Vector3, second: Vector3) -> float:
	return Vector2(first.x - second.x, first.z - second.z).length_squared()

func _rejected(reason: String) -> Dictionary:
	return {"accepted": false, "target_entity_id": 0, "reason": reason}
