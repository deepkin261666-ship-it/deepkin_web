class_name WeaponSkills
extends RefCounted

# Weapon-use skills (D-01/D-02, 2026-10-05): skills belong to weapon families, not to classes. Every landed hit
# trains the family of the weapon that dealt it; taking a hit with a shield equipped trains Shielding. Every family
# trains at the same rate for every operator (2026-12-26: class affinity removed). Skill level
# and character level both feed the shared damage formula, and items may require a family level.

const FAMILIES := [
	"skill.edge", "skill.blunt", "skill.blades", "skill.firearms", "skill.precision",
	"skill.spores", "skill.vitalism", "skill.tech", "skill.shielding",
]
# Display names (2026-10-09): Edge became "Blades" and the old Blades became "Short Blades". The IDs stay stable
# (saves, items and the wire refer to them), so skill.edge reads "Blades" and skill.blades reads "Short Blades".
const NAMES := {
	"skill.edge": "Blades", "skill.blunt": "Blunt", "skill.blades": "Short Blades", "skill.firearms": "Firearms",
	"skill.precision": "Precision", "skill.spores": "Spores", "skill.vitalism": "Vitalism", "skill.tech": "Tech",
	"skill.shielding": "Shielding",
}
## One line each: what the skill covers and what it does today (the trait numbers below; 2026-10-24 balance pass).
const DESCRIPTIONS := {
	"skill.edge": "Swords, axes and chainsaws. Heat: chained hits within 3 s deal +5 / +10 / +15% damage (a running chainsaw starts at +15%).",
	"skill.blunt": "Hammers and maces. Stagger: a blow delays the enemy's next attack. Crush: extra damage against elites and bosses.",
	"skill.blades": "Knives and daggers. Ambush: +30% damage after moving 2 m since your last hit; finishing blows on wounded humanoids.",
	"skill.firearms": "Shotguns, carbines and rifles. Suppression: each consecutive hit on the same target within 2 s adds +5% damage, up to +15%.",
	"skill.precision": "Precision rifles. +15% damage on targets 6 m or more away.",
	"skill.spores": "Spore projectors. Fire spore cartridges that poison what they hit; with one in hand, Bloom poisons enemies instead of healing.",
	"skill.vitalism": "Living weapons that fire synapse darts: they wound enemies and heal the operators they strike.",
	"skill.tech": "Energy weapons and field electronics. Each shot draws energy from the worn cell. Overcharge: +15% damage while the cell is above half.",
	"skill.shielding": "Shields. Always up while equipped (no need to raise it): 8% less damage, up to 40%; trains on every hit it blocks.",
}
## Planned uses beyond combat (presentation only; nothing reads these yet).
const LATER := {
	"skill.blunt": "Later: breaking rock.",
	"skill.blades": "Later: silent takedowns.",
	"skill.precision": "Later: weak points.",
	"skill.spores": "Later: fungal growth and area denial.",
	"skill.vitalism": "Later: stronger healing and tending the living.",
	"skill.tech": "Later: hacking terminals, doors, turrets and drones.",
	"skill.shielding": "Later: active block and parry.",
}
const MAX_LEVEL := 100
## Base XP of one training event that is not a weapon hit (a heal, a drone hit).
const XP_PER_HIT := 10
## Weapon hits train by time, not by count (2026-10-24, docs/design/WEAPON_BALANCE.md 5.4): a landed hit is worth
## XP_PER_ATTACK_SECOND × the weapon's attack interval, so every weapon trains its skill at the same
## XP per second of fighting. Fractions carry over between hits on the server (PlayerSession.skill_xp_carry).
const XP_PER_ATTACK_SECOND := 10.0
const XP_PER_BLOCKED_HIT := 8
const DAMAGE_PER_SKILL_LEVEL := 0.01
const DAMAGE_PER_CHARACTER_LEVEL := 0.006
# Shielding: armor-style mitigation of incoming damage while a shield is equipped.
const SHIELD_REDUCTION_BASE := 0.08
const SHIELD_REDUCTION_PER_LEVEL := 0.002
## Skill level a weapon of each gear tier requires in its own family (2026-10-24, WEAPON_BALANCE.md 5.5): character
## level opens the tier (RpgRules.GEAR_TIER_MIN_LEVELS), the skill earns it. Enforced by RpgRules.meets_requirements
## and required in the item data (ItemDefinition validation) for every Tier-2+ weapon.
## 2026-10-27 (docs/design/ENERGY.md "Skill curve"): T5 50 → 45 and T6 70 → 55 under the geometric curve, so a main
## skill (affinity 1.5) keeps pace with the character-level gates instead of trailing them by hundreds of hours.
const TIER_SKILL_MINIMUMS := [1, 10, 20, 35, 45, 55]

# Weapon-skill traits (2026-10-24 balance pass: percentages, so they are interval-neutral and keep their weight at
# every tier). CombatSystem applies them; tools/weapon_balance.gd prices them. Each is worth about +15 % at its
# expected uptime.
## Blades Heat: +5 % per chained hit within HEAT_WINDOW s, up to HEAT_MAX_STACKS (a chainsaw starts at the cap).
const HEAT_PERCENT_PER_STACK := 0.05
const HEAT_MAX_STACKS := 3
const HEAT_WINDOW := 3.0
## Short Blades Ambush: +30 % on a hit after moving AMBUSH_DISTANCE m since the last one (about half the hits).
const AMBUSH_PERCENT := 0.30
const AMBUSH_DISTANCE := 2.0
const AMBUSH_EXPECTED_UPTIME := 0.5
## Precision Range: +15 % at PRECISION_DISTANCE m or more.
const PRECISION_PERCENT := 0.15
const PRECISION_DISTANCE := 6.0
## Firearms Suppression: +5 % per consecutive hit on the same target within SUPPRESSION_WINDOW s, up to 3 stacks.
const SUPPRESSION_PERCENT_PER_STACK := 0.05
const SUPPRESSION_MAX_STACKS := 3
const SUPPRESSION_WINDOW := 2.0
## Tech Overcharge: +15 % while the worn cell holds more than OVERCHARGE_MIN_FRACTION of its capacity.
const OVERCHARGE_PERCENT := 0.15
const OVERCHARGE_MIN_FRACTION := 0.5
## Blunt Stagger: a hit pushes the struck mob's next attack back by stagger_bonus × STAGGER_SECONDS_PER_POINT s; a
## staggered mob cannot be staggered again for STAGGER_IMMUNITY s (no stun-lock). Crush: + armored_damage_bonus
## (a fraction) against elite and boss mobs.
const STAGGER_SECONDS_PER_POINT := 3.0
const STAGGER_IMMUNITY := 1.5

## A family's trait percentage on one hit (CombatSystem._weapon_trait_percent's numbers, without its per-fight state):
## "opening" (the first hit of a fight: one Heat / Suppression stack, a Revved chainsaw at full Heat, Ambush from the
## approach), "sustained" (the steady state: Heat / Suppression at the cap, Ambush 0 between moves) or "expected" (the
## average over a fight: Ambush on AMBUSH_EXPECTED_UPTIME of the hits). Precision assumes range, Overcharge a cell above
## half; Crush (elites and bosses only) is left out. tools/weapon_balance.gd prices weapons with it and the Skills
## screen's card (client/skill_card_data.gd) shows the same numbers.
static func trait_percent(family: String, uses_fuel: bool, mode: String) -> float:
	match family:
		"skill.edge":
			var stacks := HEAT_MAX_STACKS if mode != "opening" or uses_fuel else 1
			return HEAT_PERCENT_PER_STACK * float(stacks)
		"skill.firearms":
			return SUPPRESSION_PERCENT_PER_STACK * float(SUPPRESSION_MAX_STACKS if mode != "opening" else 1)
		"skill.precision":
			return PRECISION_PERCENT
		"skill.tech":
			return OVERCHARGE_PERCENT
		"skill.blades":
			if mode == "expected":
				return AMBUSH_PERCENT * AMBUSH_EXPECTED_UPTIME
			return AMBUSH_PERCENT if mode == "opening" else 0.0
	return 0.0

static func is_family(family: String) -> bool:
	return FAMILIES.has(family)

static func display_name(family: String) -> String:
	return str(NAMES.get(family, family.trim_prefix("skill.").capitalize()))

static func description(family: String) -> String:
	return str(DESCRIPTIONS.get(family, ""))

# Skill curve (2026-10-27, docs/design/ENERGY.md "Skill curve"; save schema v20): Tibia-style, every level costs
# XP_RATIO times the one before: XP from L to L + 1 = round(XP_BASE × XP_RATIO^(L − 1)). At XP_PER_ATTACK_SECOND (10)
# (the same for every operator since 2026-12-26): skill 10 in ~20 min of fighting, 20 in ~1.5 h, 35 in ~9.6 h, 50 in
# ~57 h, 70 in ~600 h. tools/skill_curve_report.gd prints the table.
const XP_BASE := 800.0
const XP_RATIO := 1.125
## The curve before 2026-10-27 (schema < 20): total XP = round(30 × (L − 1)^1.7). Only migration reads it.
const LEGACY_XP_SCALE := 30.0
const LEGACY_XP_EXPONENT := 1.7
static var _totals: PackedInt64Array = PackedInt64Array()

## XP from level to level + 1 (0 at MAX_LEVEL).
static func xp_to_next(level: int) -> int:
	if level < 1 or level >= MAX_LEVEL:
		return 0
	return roundi(XP_BASE * pow(XP_RATIO, float(level - 1)))

## Total skill XP needed to reach level (level 1 = 0 XP): the sum of the per-level costs.
static func xp_for_level(level: int) -> int:
	if _totals.is_empty():
		_totals.resize(MAX_LEVEL + 1)
		_totals[0] = 0
		_totals[1] = 0
		for current in range(2, MAX_LEVEL + 1):
			_totals[current] = _totals[current - 1] + xp_to_next(current - 1)
	return int(_totals[clampi(level, 1, MAX_LEVEL)])

static func legacy_xp_for_level(level: int) -> int:
	level = clampi(level, 1, MAX_LEVEL)
	return roundi(LEGACY_XP_SCALE * pow(float(level - 1), LEGACY_XP_EXPONENT))

## Saved skill XP from before the geometric curve (schema < 20) mapped onto it: the same level and the same fraction
## of the way to the next one (floored), like RpgRules.migrate_legacy_xp. Monotonic; legacy max → the new max.
static func migrate_legacy_xp(legacy_xp: int) -> int:
	var xp := maxi(0, legacy_xp)
	if xp >= legacy_xp_for_level(MAX_LEVEL):
		return max_xp()
	var level := 1
	while level < MAX_LEVEL and xp >= legacy_xp_for_level(level + 1):
		level += 1
	var start := legacy_xp_for_level(level)
	var span := maxi(1, legacy_xp_for_level(level + 1) - start)
	var fraction := float(xp - start) / float(span)
	return xp_for_level(level) + mini(xp_to_next(level) - 1, floori(fraction * float(xp_to_next(level))))

## Whether legacy (schema < 20) skills are well-formed: the same shape as is_valid, bounded by the legacy maximum.
static func is_valid_legacy(skills: Variant) -> bool:
	if not skills is Dictionary:
		return false
	for family in skills:
		var value: Variant = skills[family]
		if not family is String or not is_family(family) or typeof(value) not in [TYPE_INT, TYPE_FLOAT]:
			return false
		if not is_finite(float(value)) or float(value) < 0.0 or float(value) > float(legacy_xp_for_level(MAX_LEVEL)) or float(value) != floorf(float(value)):
			return false
	return true

static func migrate_legacy_skills(skills: Dictionary) -> Dictionary:
	var result := {}
	for family in skills:
		result[family] = migrate_legacy_xp(int(skills[family]))
	return result

static func level_for_xp(xp: int) -> int:
	var level := 1
	while level < MAX_LEVEL and xp >= xp_for_level(level + 1):
		level += 1
	return level

static func max_xp() -> int:
	return xp_for_level(MAX_LEVEL)

## Progress to the next level, 0..1.
static func progress(xp: int) -> float:
	var level := level_for_xp(xp)
	if level >= MAX_LEVEL:
		return 1.0
	var start := xp_for_level(level)
	return clampf(float(xp - start) / float(maxi(1, xp_to_next(level))), 0.0, 1.0)

## XP one training event of base_xp earns in a family: the same for every family and every operator (2026-12-26,
## docs/design/OPERATORS.md §3.3: no class affinity).
static func gain(_family: String, base_xp: int = XP_PER_HIT) -> int:
	return maxi(1, base_xp)

## Returns a copy of skills with xp added to family (capped).
## Skill XP one landed weapon hit is worth (a fraction; the server carries the remainder): equal XP per second of
## attacking for every weapon and every operator, XP_PER_ATTACK_SECOND × the interval.
static func hit_xp(_family: String, attack_interval: float) -> float:
	return XP_PER_ATTACK_SECOND * maxf(attack_interval, 0.0)

## Adds xp (fractional) to carry[family] and returns the whole XP to grant now; the fraction stays in carry.
static func take_whole_xp(carry: Dictionary, family: String, xp: float) -> int:
	var total := float(carry.get(family, 0.0)) + maxf(xp, 0.0)
	var whole := floori(total + 0.000001)
	carry[family] = maxf(0.0, total - float(whole))
	return whole

## Skill level a weapon of this gear tier requires in its family (1 = none).
static func tier_skill_minimum(tier: int) -> int:
	return int(TIER_SKILL_MINIMUMS[clampi(tier, 1, TIER_SKILL_MINIMUMS.size()) - 1])

static func with_gain(skills: Dictionary, family: String, xp: int) -> Dictionary:
	var result := skills.duplicate()
	if is_family(family) and xp > 0:
		result[family] = mini(max_xp(), int(result.get(family, 0)) + xp)
	return result

static func level_of(skills: Dictionary, family: String) -> int:
	return level_for_xp(int(skills.get(family, 0)))

## Damage multiplier from the weapon family's skill level and the character level.
static func damage_factor(skill_level: int, character_level: int) -> float:
	return 1.0 + DAMAGE_PER_SKILL_LEVEL * float(maxi(skill_level, 1) - 1) + DAMAGE_PER_CHARACTER_LEVEL * float(maxi(character_level, 1) - 1)

static func shield_reduction(shielding_level: int) -> float:
	return clampf(SHIELD_REDUCTION_BASE + SHIELD_REDUCTION_PER_LEVEL * float(maxi(shielding_level, 1) - 1), 0.0, 0.4)

static func is_valid(skills: Variant) -> bool:
	if not skills is Dictionary:
		return false
	for family in skills:
		var value: Variant = skills[family]
		if not family is String or not is_family(family) or typeof(value) not in [TYPE_INT, TYPE_FLOAT]:
			return false
		if not is_finite(float(value)) or float(value) < 0.0 or float(value) > float(max_xp()) or float(value) != floorf(float(value)):
			return false
	return true
