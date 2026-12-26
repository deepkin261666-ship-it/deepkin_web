class_name GeologyRules
extends RefCounted

# Geology rules (2026-12-25, Phase 1, docs/design/GEOLOGY.md §3, §6): the skill curve, the SPLIT scoring, the bounded
# outcome and the saved record. Pure functions: no Time, no global randomness; every RandomNumberGenerator is seeded
# from the inputs only, so the server (which decides) and the client (which only shows the score while striking)
# compute the same numbers. Content (rocks, tables, specimens) comes from GeologyCatalog by stable ids.
#
# Seeds (§6.1): a job's `shape_seed` (u32, random per job, sent to the client) drives the rock's form, its grain lines
# and junctions; it says nothing about the contents. The contents come from `contents_seed(salt, character, rolls)`:
# `salt` is made on the first job and saved, `rolls` counts completed jobs, so cancelling, walking away or
# disconnecting never re-rolls a rock.

# The curve: weapon skills' ratio with an 8x smaller base (WeaponSkills: 800 x 1.125^(L-1)).
const XP_BASE := 100.0
const XP_RATIO := 1.125
const MAX_LEVEL := 100
# SPLIT (§4.3): energy per strike 0.25 + 0.75 x accuracy; the rock cracks at 2.0, and always on the 8th strike.
const CRACK_ENERGY := 2.0
const MAX_STRIKES := 8
## Accuracy falls linearly from 1 at a junction to 0 at this angle (radians) from the nearest one.
const JUNCTION_RADIUS := 0.25
## Within this angle of a junction a strike counts as dead on (1.0): a fingertip and the wire's quantisation are never
## exact, and two true strikes should always open the rock (2026-12-25, recorded in GEOLOGY.md §15).
const JUNCTION_CORE := 0.03
const MIN_GRAIN_LINES := 3
const MAX_GRAIN_LINES := 5
# Outcome bands (§6.4, provisional).
const CLEAN_SCORE := 0.5
const PERFECT_SCORE := 0.85
const THIRD_UNIT_BASE := 0.1
const THIRD_UNIT_PER_LEVEL := 0.02
const THIRD_UNIT_CAP := 0.6
const RARITY_SHIFT_PER_LEVEL := 0.0015
const RARITY_SHIFT_CAP := 0.06
const PERFECT_RARITY_SHIFT := 0.02
# Saved record (§11).
const MAX_SALT := 281474976710655  # 2^48 - 1: exact as a JSON number (a double)
const MAX_ROLLS := 4294967295
const MAX_CATALOGUE := 64
const MAX_RECIPES := 32
const MAX_FOUND := 65535
# Strike wire format (§6.2): per strike the direction in the rock's own frame (two i16, octahedral) and ms since start.
const STRIKE_BYTES := 8
const OCTAHEDRAL_SCALE := 32767.0

static var _totals: PackedInt64Array = []

# --- the skill curve ------------------------------------------------------------------------------------------------

## XP from `level` to level + 1 (0 at MAX_LEVEL): round(100 x 1.125^(L - 1)).
static func xp_to_next(level: int) -> int:
	if level < 1 or level >= MAX_LEVEL:
		return 0
	return roundi(XP_BASE * pow(XP_RATIO, float(level - 1)))

## Total XP to reach `level`.
static func xp_for_level(level: int) -> int:
	if _totals.is_empty():
		_totals.resize(MAX_LEVEL + 1)
		_totals[0] = 0
		_totals[1] = 0
		for current in range(2, MAX_LEVEL + 1):
			_totals[current] = _totals[current - 1] + xp_to_next(current - 1)
	return int(_totals[clampi(level, 1, MAX_LEVEL)])

static func max_xp() -> int:
	return xp_for_level(MAX_LEVEL)

static func level_for_xp(xp: int) -> int:
	var level := 1
	while level < MAX_LEVEL and xp >= xp_for_level(level + 1):
		level += 1
	return level

## 0..1 of the way from the current level to the next (1 at MAX_LEVEL).
static func progress(xp: int) -> float:
	var level := level_for_xp(xp)
	if level >= MAX_LEVEL:
		return 1.0
	var start := xp_for_level(level)
	return clampf(float(xp - start) / float(maxi(xp_for_level(level + 1) - start, 1)), 0.0, 1.0)

## XP for one completed job: the rock's base x (0.75 + 0.5 x score). No class affinity (§3).
static func job_xp(base_xp: int, score: float) -> int:
	return maxi(1, roundi(float(base_xp) * (0.75 + 0.5 * clampf(score, 0.0, 1.0))))

# --- shape: grain lines and junctions -------------------------------------------------------------------------------

## The great-circle grain lines of a rock (their plane normals, unit vectors in the rock's own frame): 3-5 of them,
## never nearly parallel, so their crossings are well spread.
static func grain_lines(shape_seed: int) -> PackedVector3Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = shape_seed
	var count := rng.randi_range(MIN_GRAIN_LINES, MAX_GRAIN_LINES)
	var lines := PackedVector3Array()
	var attempts := 0
	while lines.size() < count and attempts < 64:
		attempts += 1
		var z := rng.randf_range(-1.0, 1.0)
		var phi := rng.randf() * TAU
		var ring := sqrt(maxf(0.0, 1.0 - z * z))
		var normal := Vector3(ring * cos(phi), z, ring * sin(phi))
		if lines.size() == 0 or Array(lines).all(func(other: Vector3) -> bool: return absf(other.dot(normal)) < 0.85):
			lines.append(normal)
	return lines

## Where two grain lines cross (both antipodal points of every pair): the junctions a clean strike aims for.
static func junctions(shape_seed: int) -> PackedVector3Array:
	var lines := grain_lines(shape_seed)
	var points := PackedVector3Array()
	for i in range(lines.size()):
		for j in range(i + 1, lines.size()):
			var crossing := lines[i].cross(lines[j]).normalized()
			points.append(crossing)
			points.append(-crossing)
	return points

## 1 within JUNCTION_CORE of a junction, falling to 0 at JUNCTION_RADIUS from the nearest one.
static func accuracy(junction_points: PackedVector3Array, direction: Vector3) -> float:
	if direction.length_squared() < 0.000001 or junction_points.is_empty():
		return 0.0
	var unit := direction.normalized()
	var best := PI
	for point in junction_points:
		best = minf(best, acos(clampf(point.dot(unit), -1.0, 1.0)))
	return clampf(1.0 - maxf(best - JUNCTION_CORE, 0.0) / (JUNCTION_RADIUS - JUNCTION_CORE), 0.0, 1.0)

## Crack energy one strike adds at `strike_accuracy`.
static func strike_energy(strike_accuracy: float) -> float:
	return 0.25 + 0.75 * clampf(strike_accuracy, 0.0, 1.0)

## Scores a SPLIT from its strike directions (rock frame), in order. Returns {"cracked", "crack_strike" (how many
## strikes it took; 0 = not cracked), "score" (mean accuracy up to the cracking strike, 0..1), "energy", "accuracies"}.
## Strikes after the crack are ignored; the 8th always cracks it.
static func split_score(shape_seed: int, directions: Array) -> Dictionary:
	var points := junctions(shape_seed)
	var energy := 0.0
	var total := 0.0
	var accuracies: Array[float] = []
	for index in range(mini(directions.size(), MAX_STRIKES)):
		var hit := accuracy(points, directions[index])
		accuracies.append(hit)
		total += hit
		energy += strike_energy(hit)
		if energy >= CRACK_ENERGY - 0.000001 or index + 1 >= MAX_STRIKES:
			return {"cracked": true, "crack_strike": index + 1, "score": total / float(index + 1), "energy": energy, "accuracies": accuracies}
	return {"cracked": false, "crack_strike": 0, "score": total / float(maxi(accuracies.size(), 1)), "energy": energy, "accuracies": accuracies}

## ROUGH / CLEAN / PERFECT for the result card.
static func score_word(score: float) -> String:
	if score >= PERFECT_SCORE:
		return "PERFECT SPLIT"
	return "CLEAN SPLIT" if score >= CLEAN_SCORE else "ROUGH SPLIT"

# --- strike wire format ---------------------------------------------------------------------------------------------

## A unit vector as two i16 (octahedral encoding).
static func encode_direction(direction: Vector3) -> Vector2i:
	var n := direction.normalized() if direction.length_squared() > 0.0 else Vector3.UP
	n /= absf(n.x) + absf(n.y) + absf(n.z)
	var p := Vector2(n.x, n.z)
	if n.y < 0.0:
		p = Vector2((1.0 - absf(n.z)) * signf(n.x if n.x != 0.0 else 1.0), (1.0 - absf(n.x)) * signf(n.z if n.z != 0.0 else 1.0))
	return Vector2i(clampi(roundi(p.x * OCTAHEDRAL_SCALE), -32767, 32767), clampi(roundi(p.y * OCTAHEDRAL_SCALE), -32767, 32767))

static func decode_direction(encoded: Vector2i) -> Vector3:
	var p := Vector2(float(encoded.x), float(encoded.y)) / OCTAHEDRAL_SCALE
	var n := Vector3(p.x, 1.0 - absf(p.x) - absf(p.y), p.y)
	if n.y < 0.0:
		n = Vector3((1.0 - absf(p.y)) * signf(p.x if p.x != 0.0 else 1.0), n.y, (1.0 - absf(p.x)) * signf(p.y if p.y != 0.0 else 1.0))
	return n.normalized()

## The direction a strike carries after the wire (so the client scores exactly what the server will).
static func quantized(direction: Vector3) -> Vector3:
	return decode_direction(encode_direction(direction))

## Strikes [{"direction": Vector3, "ms": int}] as the FINISH blob (8 bytes a strike, at most MAX_STRIKES).
static func encode_strikes(strikes: Array) -> PackedByteArray:
	var stream := StreamPeerBuffer.new()
	stream.big_endian = true
	for strike in strikes.slice(0, MAX_STRIKES):
		var encoded := encode_direction(strike.direction)
		stream.put_16(encoded.x)
		stream.put_16(encoded.y)
		stream.put_32(clampi(int(strike.get("ms", 0)), 0, 0x7fffffff))
	return stream.data_array

## The strikes of a FINISH blob, or null when malformed (wrong size, more than MAX_STRIKES, time running backwards).
static func decode_strikes(blob: PackedByteArray) -> Variant:
	if blob.is_empty() or blob.size() % STRIKE_BYTES != 0 or blob.size() / STRIKE_BYTES > MAX_STRIKES:
		return null
	var stream := StreamPeerBuffer.new()
	stream.big_endian = true
	stream.data_array = blob
	var strikes: Array = []
	var last := 0
	for _index in range(blob.size() / STRIKE_BYTES):
		var x := stream.get_16()
		var y := stream.get_16()
		var ms := stream.get_32()
		if ms < last or ms < 0:
			return null
		last = ms
		strikes.append({"direction": decode_direction(Vector2i(x, y)), "ms": ms})
	return strikes

# --- the contents roll and the bounded outcome ----------------------------------------------------------------------

## The seed of a job's contents: fixed by the character's salt and its count of completed jobs, never by the job.
static func contents_seed(salt: int, character_id: String, rolls: int) -> int:
	var digest := ("geology|%d|%s|%d" % [salt, character_id, rolls]).sha256_text()
	return ("0x" + digest.substr(0, 15)).hex_to_int()

## A fresh 48-bit salt (the server's own RNG, once per character).
static func new_salt(rng: RandomNumberGenerator) -> int:
	return (int(rng.randi()) << 16 | (int(rng.randi()) & 0xffff)) % MAX_SALT + 1

## The chance of the third concentrate unit on a perfect split: 10 % at level 1, +2 pp a level, 60 % at most.
static func third_unit_chance(level: int) -> float:
	return minf(THIRD_UNIT_CAP, THIRD_UNIT_BASE + THIRD_UNIT_PER_LEVEL * float(maxi(level, 1) - 1))

## Probabilities of common / uncommon / rare / exceptional for a table at `level` and `score`: up to 6 pp (0.15 pp a
## level) plus 2 pp on a perfect split move from common into rare + exceptional, in their base ratio.
static func tier_probabilities(weights: Array, level: int, score: float) -> Array[float]:
	var total := 0.0
	for weight in weights:
		total += float(weight)
	var p: Array[float] = []
	for weight in weights:
		p.append(float(weight) / total if total > 0.0 else 0.0)
	var shift := minf(RARITY_SHIFT_CAP, RARITY_SHIFT_PER_LEVEL * float(maxi(level, 1) - 1))
	if score >= PERFECT_SCORE:
		shift += PERFECT_RARITY_SHIFT
	shift = minf(shift, p[0])
	var high := p[2] + p[3]
	if high > 0.0 and shift > 0.0:
		p[2] += shift * p[2] / high
		p[3] += shift * p[3] / high
		p[0] -= shift
	return p

## The outcome of one SPLIT of `rock_id`. Four draws in a fixed order from `contents_seed` (yield, geode, tier, pick),
## so the same contents always give the same skeleton; skill and score move it only within the bands of §6.4.
## Returns {"outputs": [{"item", "quantity"}], "specimen": item id or "", "tier": 0..3 or -1, "xp": int, "ok": bool}.
static func resolve(rock_id: String, contents: int, score: float, level: int) -> Dictionary:
	var rock := GeologyCatalog.rock(rock_id)
	if rock.is_empty():
		return {"ok": false, "outputs": [], "specimen": "", "tier": -1, "xp": 0}
	var rng := RandomNumberGenerator.new()
	rng.seed = contents
	var u_yield := rng.randf()
	var u_geode := rng.randf()
	var u_tier := rng.randf()
	var u_pick := rng.randf()
	var outputs: Array = []
	var specimen := ""
	var tier := -1
	if rock.has("output"):
		var units := 1
		if score >= CLEAN_SCORE:
			units += 1
		if score >= PERFECT_SCORE and u_yield < third_unit_chance(level):
			units += 1
		outputs.append({"item": str(rock.output), "quantity": units})
		if rock.has("geode") and u_geode < float(rock.get("geode_chance", 0.0)):
			outputs.append({"item": str(rock.geode), "quantity": 1})
	else:
		var table := GeologyCatalog.table(GeologyCatalog.table_for(rock_id, level))
		var p := tier_probabilities(table.get("weights", [1, 0, 0, 0]), level, score)
		var cumulative := 0.0
		tier = GeologyCatalog.TIERS.size() - 1
		for index in range(p.size()):
			cumulative += p[index]
			if u_tier < cumulative:
				tier = index
				break
		# A tier with no specimens in this table (weight 0) falls back to the nearest lower tier that has some.
		var pools: Dictionary = table.get("specimens", {})
		while tier > 0 and (pools.get(GeologyCatalog.TIERS[tier], []) as Array).is_empty():
			tier -= 1
		var pool: Array = pools.get(GeologyCatalog.TIERS[tier], [])
		specimen = str(pool[mini(int(u_pick * pool.size()), pool.size() - 1)])
		outputs.append({"item": specimen, "quantity": 1})
	return {"ok": true, "outputs": outputs, "specimen": specimen, "tier": tier, "xp": job_xp(int(rock.get("xp", 20)), score)}

# --- room for the outputs (2026-12-25, full-bag handling) ------------------------------------------------------------

## The largest outputs a SPLIT of `rock_id` can give at `level`, as alternatives (one is what actually comes out):
## an ore gives its concentrate ×3 plus its geode; a geode gives one specimen of its table (any of them).
## [[{"item", "quantity"}, …], …]; [] for an unknown rock. Content comes from the catalogue, never item names.
static func largest_outputs(rock_id: String, level: int) -> Array:
	var rock := GeologyCatalog.rock(rock_id)
	if rock.is_empty():
		return []
	if rock.has("output"):
		var outputs: Array = [{"item": str(rock.output), "quantity": 3}]
		if rock.has("geode"):
			outputs.append({"item": str(rock.geode), "quantity": 1})
		return [outputs]
	var alternatives: Array = []
	var pools: Dictionary = GeologyCatalog.table(GeologyCatalog.table_for(rock_id, level)).get("specimens", {})
	for tier in pools:
		for specimen in pools[tier]:
			alternatives.append([{"item": str(specimen), "quantity": 1}])
	return alternatives

## Puts `outputs` ([{"item", "quantity"}]) into a copy of `inventory`, each unit while it fits (a cell or stack room,
## and the carry cap as BankRules.fits_carry judges it against `before`). What does not fit is counted per output.
## Returns {"inventory": PlayerInventory, "dropped": [int per output]}. The server drops that remainder at the
## operator's feet; the client uses it only to warn.
static func place_outputs(inventory: PlayerInventory, outputs: Array, before: PlayerInventory, equipment: EquipmentLoadout, carry_cap: float) -> Dictionary:
	var candidate := inventory.copy()
	var dropped: Array = []
	for entry in outputs:
		var left := int(entry.quantity)
		while left > 0:
			var trial := candidate.copy()
			if not trial.add(str(entry.item), 1) or not BankRules.fits_carry(trial, before, equipment, carry_cap):
				break
			candidate = trial
			left -= 1
		dropped.append(left)
	return {"inventory": candidate, "dropped": dropped}

## True when splitting the rock in `cell` might leave something on the ground: one unit of the rock leaves (its cell
## frees when the stack runs out), then the largest outputs of every alternative must fit. A warning only: the job
## may still start, and the server drops what does not fit at the operator's feet.
static func outputs_may_not_fit(rock_id: String, inventory: PlayerInventory, cell: int, equipment: EquipmentLoadout, carry_cap: float, level: int) -> bool:
	var alternatives := largest_outputs(rock_id, level)
	if alternatives.is_empty() or inventory == null:
		return false
	var after := inventory.copy()
	if str(after.item_at(cell).get("item_id", "")) != rock_id or not after.remove_at(cell, 1):
		return false
	for outputs in alternatives:
		var placed := place_outputs(after, outputs, inventory, equipment, carry_cap)
		for left in placed.dropped:
			if int(left) > 0:
				return true
	return false

# --- the saved record (§11) -----------------------------------------------------------------------------------------

static func empty_record() -> Dictionary:
	return {"xp": 0, "salt": 0, "rolls": 0, "catalogue": {}, "recipes": []}

static func level_of(record: Dictionary) -> int:
	return level_for_xp(int(record.get("xp", 0)))

## A saved "geology" block is valid when it holds only whole xp (0..max), salt (0..2^48), rolls (u32), a catalogue of
## at most 64 specimen-shaped ids with found 1..65535 and best 0..3, and at most 32 recipe ids.
static func is_valid_record(value: Variant) -> bool:
	if not value is Dictionary:
		return false
	for key in value:
		if not str(key) in ["xp", "salt", "rolls", "catalogue", "recipes"]:
			return false
	if not _whole(value.get("xp", 0), 0, max_xp()) or not _whole(value.get("salt", 0), 0, MAX_SALT) or not _whole(value.get("rolls", 0), 0, MAX_ROLLS):
		return false
	var catalogue: Variant = value.get("catalogue", {})
	if not catalogue is Dictionary or catalogue.size() > MAX_CATALOGUE:
		return false
	for item_id in catalogue:
		var entry: Variant = catalogue[item_id]
		if not item_id is String or not ContentId.is_valid(item_id) or not entry is Dictionary or entry.size() > 2:
			return false
		if not _whole(entry.get("found", 0), 1, MAX_FOUND) or not _whole(entry.get("best", 0), 0, 3):
			return false
	var recipes: Variant = value.get("recipes", [])
	if not recipes is Array or recipes.size() > MAX_RECIPES:
		return false
	for recipe_id in recipes:
		if not recipe_id is String or not ContentId.is_valid(recipe_id):
			return false
	return true

## A loaded record against today's content: numbers become ints, unknown specimens are dropped (content migration).
## Recipes are kept as they are until Phase 3 gives them a catalogue.
static func normalized_record(value: Dictionary) -> Dictionary:
	var catalogue := {}
	var raw_catalogue: Dictionary = value.get("catalogue", {})
	for item_id in raw_catalogue:
		if GeologyCatalog.is_specimen(str(item_id)):
			catalogue[str(item_id)] = {"found": int(raw_catalogue[item_id].get("found", 1)), "best": int(raw_catalogue[item_id].get("best", 0))}
	var recipes: Array = []
	for recipe_id in value.get("recipes", []):
		recipes.append(str(recipe_id))
	return {"xp": int(value.get("xp", 0)), "salt": int(value.get("salt", 0)), "rolls": int(value.get("rolls", 0)), "catalogue": catalogue, "recipes": recipes}

## The record after one completed job: XP added (capped), one more roll, the specimen counted. A copy.
static func with_job(record: Dictionary, xp_gained: int, specimen: String = "") -> Dictionary:
	var next := record.duplicate(true)
	next.xp = mini(int(record.get("xp", 0)) + maxi(xp_gained, 0), max_xp())
	next.rolls = mini(int(record.get("rolls", 0)) + 1, MAX_ROLLS)
	if not specimen.is_empty():
		var catalogue: Dictionary = next.get("catalogue", {})
		if catalogue.has(specimen) or catalogue.size() < MAX_CATALOGUE:
			var entry: Dictionary = catalogue.get(specimen, {"found": 0, "best": 0})
			catalogue[specimen] = {"found": mini(int(entry.found) + 1, MAX_FOUND), "best": int(entry.best)}
		next.catalogue = catalogue
	return next

static func _whole(value: Variant, low: int, high: int) -> bool:
	return typeof(value) in [TYPE_INT, TYPE_FLOAT] and is_finite(float(value)) and float(value) == floorf(float(value)) and float(value) >= float(low) and float(value) <= float(high)
