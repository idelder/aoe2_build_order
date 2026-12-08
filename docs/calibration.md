# Calibration notes

What the model assumes, where each number comes from, and how it compares with reference builds.
Reference data is in [research/](research) (collected by a research agent; see `constants.md`,
`summary.md`, `build_orders.json`). The reference sites are community build pages, not replay
statistics, so treat agreement as "plausible", not "verified".

## Result: Dark Age economy vs reference Feudal arrivals

The model's fastest Feudal arrival with at least N villagers at the click
(Vikings, Arabia, no-idle Town Center on):

| Villagers at click | Reference arrival (aoe2coach / aoebuddy) | Model |
|---|---|---|
| 18 | 8:50 (530 s) | 536 s (+6 s) |
| 19 | 9:15 (555 s) | 561 s (+6 s) |
| 21 | 9:40 (580 s) | 611 s (+31 s) |

The 16/17/20 villager rows are dominated by search noise (the target means "at least N") and are not
informative. Caveats: reference "arrival" is the page's "perfect landing time"; click time is not stated.

## Sourced constants (see `docs/research/constants.md` for URLs and conflicts)

| Constant | Value used | Source / status |
|---|---|---|
| Villager train time | 25 s | wiki, high confidence |
| Gather rates (wood/gold/stone/berries/sheep/hunt/farm) | 0.39 / 0.38 / 0.36 / 0.31 / 0.33 / 0.41 / 0.32 per s | wiki Villager page |
| Carry capacity | 10; huntables 35 | wiki Villager page |
| Villager walk speed | 0.8 tiles/s | wiki |
| Arabia food | 8 sheep x100, 2 boar x340, 6 berries x125 = 750 | wiki Arabia/Boar/Berry pages (conflicts noted) |
| Straggler wood | 5 trees x125 = 625 | wiki Tree page (tree count is the user's figure, not sourced) |
| Farm | 60 wood, 15 s, 175 food, 1 villager | wiki / user |
| Farm techs | Horse Collar +75, Heavy Plow +125, Crop Rotation +175 food per farm (not gather rate) | aoe2db.com |
| Wood techs | +20%, +20%, +10% | aoe2db.com, wiki |
| Gold/stone techs | +15% each | aoe2db.com |
| Wheelbarrow / Hand Cart | +25% / +50% carry, +10% speed each (capacity 10 -> 13 -> 20) | aoe2db.com, wiki |
| Boar / carcass rot | 0.4 / 0.25 food per s per carcass | wiki Hunt page, user |
| Max gatherers per carcass | 6 (sheep/deer), 8 (boar) | user |
| Feudal / Castle requirements | any 2 of Barracks, Mill, Lumber Camp, Mining Camp / any 2 of Archery Range, Stable, Blacksmith, Market | wiki, ageofempires.com |
| Imperial requirement | 2 of Monastery, University, Siege Workshop, or 1 Castle | wiki, ageofempires.com |
| Building prerequisites | Farm/Market need Mill, Archery Range/Stable need Barracks, Siege Workshop needs Blacksmith | `building_prereqs.md` |
| Unit/tech production building and age | per civ tech tree | SiegeEngineers aoe2techtree `data/trees/` |
| Villager lure time | 30 s | **assumption**, no source found |
| Villager switch walk | 10 s | user |
| Walk distances (tiles): sheep/boar 0, berries/gold/stone/camp wood 1, farm 1.5, stragglers 2.5 | | user |
| Walk time from the Town Center to a source (s) | sheep 1, boar 1, stragglers 3, berries 8, farm 5, camp wood/gold/stone 12 | rough guesses, except as stated by user |
| Max berry gatherers | 10 | user |

## Not modelled

Fishing, trading, Docks, relics, market buy/sell, walls and towers, multiple Town Centers beyond
a target, unit combat, builder walking between jobs, the boar kill-timing decision (a carcass is killed
as soon as one villager works it), age-dependent civ effects other than those listed in `Civ`.
Per-civ economy bonuses the converter could not express are listed in `Civ.unmodelled`
(inspect `Civ.unmodelled` via `civ_bonus("<civ>").unmodelled`).

## Deer (assumptions, not sourced)
- 140 food per deer, first arrival 180 s (scout must find sheep first), then one every 60 s.
- 4 deer on Arabia (deer), 3 on Arena (both user-specified), 1 tile walk.

## Boar lure timing and Black Forest (assumptions)
- Boars have to be scouted, so on Arabia and Arena the earliest lure is 60 s into the game (`FIRST_LURE_S`, user). A lure
  requested earlier waits until 60 s.
- **Black Forest**: wiki gives 8 sheep, 6 berry bushes, 2 boars, 4 deer and mines per player. Assumed: boars are visible
  from the start (no lure delay), deer are scout-pushed as on Arabia, and berries, mines and the woodline are about
  12 tiles away (a 15 s walk). The woodline is unlimited. Stragglers (the few trees by the Town Center) are the same
  short walk and amount on every map (user).

## Chickens (Arabia (chickens) map)
Source: user-supplied tables from the r/aoe2 thread "Let's talk about chickens" (1jyvkae); the page itself could not be fetched.
- 7 chickens (wiki: 6-8) x 75 food (wiki Wild Chicken page), all present from the start.
- Rot 0.125 food/s per killed chicken (wiki: half the deer rate). Max 2 villagers per chicken (the thread's tables show 2 per chicken is the best food/min).
- Chickens are about a 10 s walk each way from the Town Center (user), modelled as 8 tiles at 0.8 tiles/s, with a 10 s initial walk.
- **Chicken Mill (optional)**: the optimiser may build a separate Mill beside the chickens (user). Once it exists the chickens drop off there, 2 tiles away (they are a little spread out), instead of at the Town Center. It is a different building from the berry Mill and from plain farm Mills, and it serves only chickens (plus 8 farms like any Mill).
- Mill roles: `berry_mill` is the only drop-off for berries, `chicken_mill` the only one for chickens, and plain `mill` (any number) serves farms only. Each Mill, like the Town Center, supports 8 farms. Any Mill counts towards the Feudal requirement and the Farm prerequisite.
- Gather rate: 0.28 food/s at 35 carry, chosen so the model's output matches the thread's tables
  (6 chickens, 2 villagers each: thread 338 food and 15.2 F/min per villager far, 15.4 with a Mill; model about 350 food, 13.5 F/min far, about 15 with a Mill 2 tiles away).
  The thread shows a Mill adds little over a long walk; the model shows a gain of roughly 10%, which the Mill's cost must beat.
- Civ hunting bonuses are not applied to chickens (only the all-food bonuses).
- Build walk (user): a building costs a 10 s walk to the site, except houses and farms, or when another building of the same type is already being built. Builders return to work with no walk back.
- Construction time with n builders (wiki, user-supplied): `3t / (n + 2)`, so 1 builder takes t, 2 take 0.75t, 3 take 0.6t, 4 take 0.5t. The walk is added on top. The beam tries 1/3/6 builders for Town Centers and 5/10/15 for Castles (`BUILDER_OPTIONS`).
- Simulation steps on a 5 s grid (`GRID_S`) so results do not depend on how a wait is split; `replay` is lenient (skips actions that became unreachable) and `replay_timed` pins recorded times.
- Rot 0.25/s, max 5 gatherers per deer (user-specified).
