class_name PowerChips
extends RefCounted

## Power chips (2026-12-26, docs/design/OPERATORS.md §4): the C power, its always-on passive and the energy key skills
## an operator has come from the chip worn in MOD I (EquipmentLoadout.SLOT_MODIFICATION_1), never from a class. This is
## the single place that reads the worn chip; the server (authority) and the client (HUD, prediction, presentation)
## both call it with a loadout or the replicated equipment slots. No chip worn: no power on C, no passive, no
## key-skill efficiency. MOD II stays locked until a second slot is designed (§14 Later).

const SLOT := EquipmentLoadout.SLOT_MODIFICATION_1
const LOCKED_SLOT := EquipmentLoadout.SLOT_MODIFICATION_2
const MOMENTUM := "passive.momentum"
const TRAILBLAZER := "passive.trailblazer"
const REGROWTH := "passive.regrowth"
const RELAY := "passive.relay"
const PASSIVES := [MOMENTUM, TRAILBLAZER, REGROWTH, RELAY]
const PASSIVE_NAMES := {
	MOMENTUM: "Momentum", TRAILBLAZER: "Trailblazer", REGROWTH: "Regrowth", RELAY: "Relay",
}
const PASSIVE_DESCRIPTIONS := {
	MOMENTUM: "Every third hit you take braces you (35% less damage) and allies within 5 m (20% less) for 2 s.",
	TRAILBLAZER: "Hitting a target you hit in the last 4 s deals 8% more damage.",
	REGROWTH: "Out of combat you regenerate 2 health every 2 s.",
	RELAY: "Overload also gives allies within 8 m +5 energy and takes 2 s off their Dash.",
}
## Seconds a newly fitted chip's power waits before it can fire (the C cooldown shows it): stops swap-fire-swap.
const CHIP_BOOT_SECONDS := 6.0
## The role each chip suits, one short line (2026-12-26, the first chip window, client/chip_picker.gd).
const ROLES := {
	"item.chip.bastion": "Frontline · take the hits", "item.chip.long_shot": "Range · hit from far",
	"item.chip.bloom": "Support · keep the crew up", "item.chip.overload": "Burst · one huge hit",
}
## Every chip in the game, in the chip case's order.
const ALL := ["item.chip.bastion", "item.chip.long_shot", "item.chip.bloom", "item.chip.overload"]
## Shoulder emblem shape per chip (presentation; OperatorHeadgear draws it): anvil, chevron, leaf, three nodes.
const EMBLEMS := {
	"item.chip.bastion": "emblem.anvil", "item.chip.long_shot": "emblem.chevron",
	"item.chip.bloom": "emblem.leaf", "item.chip.overload": "emblem.nodes",
}

## The chip id worn in MOD I of these equipment slots ({slot: item id}), or "".
static func chip_in(slots: Dictionary) -> String:
	var item_id := str(slots.get(SLOT, ""))
	return item_id if is_chip(item_id) else ""

static func chip_of(loadout: EquipmentLoadout) -> String:
	return chip_in(loadout.slots) if loadout != null else ""

## An item whose definition carries a valid chip block.
static func is_chip(item_id: String) -> bool:
	return not spec(item_id).is_empty()

## {"power", "passive", "key_skills"} of a chip item, or {}.
static func spec(item_id: String) -> Dictionary:
	if item_id.is_empty():
		return {}
	var definition := ItemDefinition.load_by_id(item_id)
	return definition.chip.duplicate(true) if definition != null and not definition.chip.is_empty() else {}

static func power_of(loadout: EquipmentLoadout) -> String:
	return power_in(loadout.slots) if loadout != null else ""

static func power_in(slots: Dictionary) -> String:
	return str(spec(chip_in(slots)).get("power", ""))

static func passive_of(loadout: EquipmentLoadout) -> String:
	return passive_in(loadout.slots) if loadout != null else ""

static func passive_in(slots: Dictionary) -> String:
	return str(spec(chip_in(slots)).get("passive", ""))

static func key_skills_of(loadout: EquipmentLoadout) -> Array[String]:
	return key_skills_in(loadout.slots) if loadout != null else ([] as Array[String])

static func key_skills_in(slots: Dictionary) -> Array[String]:
	var result: Array[String] = []
	for family in spec(chip_in(slots)).get("key_skills", []):
		result.append(str(family))
	return result

static func emblem_in(slots: Dictionary) -> String:
	return str(EMBLEMS.get(chip_in(slots), ""))

## The chip a power belongs to ("" for none or Dash).
static func chip_for_power(power_id: String) -> String:
	for chip_id in ALL:
		if str(spec(chip_id).get("power", "")) == power_id:
			return chip_id
	return ""

static func passive_name(passive_id: String) -> String:
	return str(PASSIVE_NAMES.get(passive_id, passive_id))

static func passive_description(passive_id: String) -> String:
	return str(PASSIVE_DESCRIPTIONS.get(passive_id, ""))

## Validation for ItemDefinition: a chip block names a C power (not Dash), a known passive and known skill families.
static func is_valid_spec(value: Variant) -> bool:
	if not value is Dictionary or (value as Dictionary).size() != 3:
		return false
	var power := str(value.get("power", ""))
	if not CombatSkills.ALL.has(power) or power == CombatSkills.DASH or not PASSIVES.has(str(value.get("passive", ""))):
		return false
	var families: Variant = value.get("key_skills", [])
	if not families is Array or (families as Array).is_empty():
		return false
	for family in families:
		if not family is String or not WeaponSkills.is_family(family):
			return false
	return true
