extends RefCounted

# Death penalty (2026-10-10, docs/PROGRESSION.md "Death"). Pure rules: the server builds the post-death character
# from copies with apply(), saves it, and only then drops the remains and changes the live session.
#
#   - Experience: lose XP_LOSS_FRACTION of the current total XP (Tibia-like; can cost a level), never below 0 (the
#     floor of level 1).
#   - Weapon skills: each family loses SKILL_XP_LOSS_FRACTION of its XP (can cost a skill level), never below 0.
#   - The worn backpack ALWAYS drops, with everything in it, into the remains at the death spot.
#   - Extra drops: with EXTRA_DROP_CHANCE one more item, then with SECOND_DROP_CHANCE a second, each picked uniformly
#     from the worn items in EXTRA_DROP_SLOTS and the non-empty, non-bag pouch cells (a whole stack). The battery and
#     the tool (drill) never drop: they are what gets an operator back on their feet. Nor does the worn power chip
#     (MOD I; MOD II is locked) since 2026-12-26 (docs/design/OPERATORS.md §4.3); spare chips in the bag drop with it.
#   - Cover (2027-01-01, docs/design/DEATH_INSURANCE.md): apply() takes the death's terms (CoverRules.death_terms):
#     policies cut the XP / skill loss fractions (never to zero), a salvage tag stops the extra drops (the rng is
#     still drawn, so what it would have dropped is counted as kept). The backpack drops whatever the cover.

const XP_LOSS_FRACTION := 0.10
const SKILL_XP_LOSS_FRACTION := 0.05
const EXTRA_DROP_CHANCE := 0.5
const SECOND_DROP_CHANCE := 0.25
const EXTRA_DROP_SLOTS := [
	EquipmentLoadout.SLOT_HEAD, EquipmentLoadout.SLOT_CHEST, EquipmentLoadout.SLOT_ARMS, EquipmentLoadout.SLOT_LEGS,
	EquipmentLoadout.SLOT_BOOTS, EquipmentLoadout.SLOT_PRIMARY_WEAPON, EquipmentLoadout.SLOT_SECONDARY_WEAPON,
	EquipmentLoadout.SLOT_LIGHT,
]
## Seconds the remains stay in the world before they (and whatever is still in them) crumble away.
const CORPSE_DECAY_SECONDS := 1800.0
## Seconds between death and the server respawning the operator at their bound hub.
const RESPAWN_DELAY_SECONDS := 4.0
const REMAINS_ITEM_ID := "item.container.operator_remains"

static func xp_after_death(total_xp: int, fraction: float = XP_LOSS_FRACTION) -> int:
	var xp := maxi(0, total_xp)
	return maxi(0, xp - floori(float(xp) * fraction))

static func skills_after_death(skills: Dictionary, fraction: float = SKILL_XP_LOSS_FRACTION) -> Dictionary:
	var result := {}
	for family in skills:
		var xp := maxi(0, int(skills[family]))
		result[family] = maxi(0, xp - floori(float(xp) * fraction))
	return result

## The character after a death, built on copies: {inventory, equipment, experience, skills, corpse_cells, items,
## skill_losses, xp_lost, xp_saved, skill_xp_saved, items_kept}. corpse_cells go into the remains (the backpack first,
## as a bag cell with its contents); items/skill_losses feed the DeathReport. rng decides the extra drops (seed it for
## tests). terms: the cover (CoverRules.death_terms: "xp_loss", "skill_loss", "tag"); {} = no cover.
static func apply(inventory: PlayerInventory, equipment: EquipmentLoadout, total_xp: int, skills: Dictionary, rng: RandomNumberGenerator, terms: Dictionary = {}) -> Dictionary:
	var xp_fraction := clampf(float(terms.get("xp_loss", XP_LOSS_FRACTION)), 0.0, XP_LOSS_FRACTION)
	var skill_fraction := clampf(float(terms.get("skill_loss", SKILL_XP_LOSS_FRACTION)), 0.0, SKILL_XP_LOSS_FRACTION)
	var tagged := bool(terms.get("tag", false))
	var items_kept := 0
	var next_inventory := inventory.copy()
	var next_equipment := equipment.copy()
	var corpse_cells: Array = []
	var items: Array = []
	var backpack := next_equipment.get_item(EquipmentLoadout.SLOT_BACKPACK)
	if not backpack.is_empty():
		var contents := next_inventory.take_cells_from(PlayerInventory.POUCH_CELLS)
		next_equipment.take(EquipmentLoadout.SLOT_BACKPACK)
		corpse_cells.append({"item_id": backpack, "quantity": 1, "contents": contents})
		items.append({"item_id": backpack, "quantity": 1, "contents": contents.filter(func(cell): return not cell.is_empty()).size(), "worn": true})
	next_inventory.capacity = PlayerInventory.capacity_for(next_equipment)
	var candidates: Array = []
	for slot in EXTRA_DROP_SLOTS:
		if not next_equipment.get_item(slot).is_empty():
			candidates.append({"slot": slot})
	for index in range(mini(PlayerInventory.POUCH_CELLS, next_inventory.slots.size())):
		var cell := next_inventory.item_at(index)
		if not cell.is_empty() and not cell.has("contents"):
			candidates.append({"cell": index})
	var extra := 0
	if rng.randf() < EXTRA_DROP_CHANCE:
		extra = 1
		if rng.randf() < SECOND_DROP_CHANCE:
			extra = 2
	for _drop in extra:
		if candidates.is_empty():
			break
		if tagged:
			# The salvage tag: the roll happened, nothing is taken (the same draws, so a tagged death is comparable).
			candidates.pop_at(rng.randi_range(0, candidates.size() - 1))
			items_kept += 1
			continue
		var picked: Dictionary = candidates.pop_at(rng.randi_range(0, candidates.size() - 1))
		var cell: Dictionary
		if picked.has("slot"):
			# The worn cell with its improvements (2026-12-27): an improved weapon drops as it was.
			cell = next_equipment.take(picked.slot)
		else:
			cell = next_inventory.slots[picked.cell].duplicate(true)
			next_inventory.slots[picked.cell] = {}
		corpse_cells.append(cell)
		items.append({"item_id": str(cell.item_id), "quantity": int(cell.quantity), "contents": 0, "worn": picked.has("slot")})
	var next_xp := xp_after_death(total_xp, xp_fraction)
	var next_skills := skills_after_death(skills, skill_fraction)
	# Worn gear the operator no longer qualifies for after losing a level or skill level comes off (saves require
	# a valid loadout): into a free pouch cell, else into the remains with the rest.
	var next_level := RpgRules.level_for_total_xp(next_xp)
	for slot in EquipmentLoadout.SLOT_ORDER:
		var worn_id := next_equipment.get_item(slot)
		if worn_id.is_empty() or RpgRules.meets_requirements(ItemDefinition.load_by_id(worn_id), next_level, next_skills):
			continue
		var cell := next_equipment.take(slot)
		if next_inventory.put_cell(cell) < 0:
			corpse_cells.append(cell)
			items.append({"item_id": worn_id, "quantity": 1, "contents": 0, "worn": true})
	next_inventory._trim()
	var skill_losses: Array = []
	for family in WeaponSkills.FAMILIES:
		var before := int(skills.get(family, 0))
		var after := int(next_skills.get(family, 0))
		if before > after:
			skill_losses.append({"family": family, "xp_lost": before - after, "level_before": WeaponSkills.level_for_xp(before), "level_after": WeaponSkills.level_for_xp(after)})
	return {
		"inventory": next_inventory,
		"equipment": next_equipment,
		"experience": next_xp,
		"xp_lost": maxi(0, total_xp) - next_xp,
		"skills": next_skills,
		"skill_losses": skill_losses,
		"corpse_cells": corpse_cells,
		"items": items,
		"xp_saved": maxi(0, next_xp - xp_after_death(total_xp)),
		"skill_xp_saved": _total(next_skills) - _total(skills_after_death(skills)),
		"items_kept": items_kept,
	}

static func _total(skills: Dictionary) -> int:
	var sum := 0
	for family in skills:
		sum += int(skills[family])
	return sum
