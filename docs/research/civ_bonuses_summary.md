# Civ economy bonuses - summary

Source: in-game civ help strings in aoe2techtree data (https://github.com/SiegeEngineers/aoe2techtree/blob/master/data/data.json, local copy data/data.json + locales_en.json). Full structured data with raw wording: civ_bonuses.json.

Coverage: all 56 civs present in that data (base 45 + DLC/Chronicles/Three Kingdoms civs incl. Danes, Jurchens, Khitans, Mapuche, Muisca, Saxons, Shu, Tupi, Varangians, Wei, Wu). Every civ completed; none skipped.

Caveats: (1) Bonus wording is the source text; the data snapshot may lag the newest patch (e.g. numbers differ from wiki in places). (2) Unique-tech costs/times were NOT available in the source data (null) - not invented. Unique tech age (castle/imperial) is inferred from listing order. (3) Start resources listed are DELTAS to the standard start. (4) "free/faster/-%" interpretations into multipliers are mine; raw text is attached to every entry. (5) Team bonuses are listed separately (they also apply to the owning player in DE). (6) Not in source: exact scope of Mongols "Hunters", Saxons max discount value kept as text, Bulgarian TC stone discount age unspecified, Muisca age-up discount ages ambiguous (help text says "next Age"; fandom Imperial page lists Imperial). (7) Civs with no economy bonus in the text (Persians excepted) simply have empty arrays: Gurjaras etc. are listed with other_econ only.

## Armenians
- [building_cost] Mule Carts cost -25%
- [other_econ] Mule Cart technology effects +40%

## Aztecs
- [start] Start with +50 gold
- [villager] Villagers carry +3
- [production_speed] Military Units train +15% faster

## Bengalis
- [unique_techs] Mahayana (Villagers and Monks take -10% population space)
- [other_econ] Town Centers spawn 2 Villagers when the next Age is reached
- [team_bonus_econ] (TEAM) Trade Units generate +10% food in addition to gold

## Berbers
- [villager] Villagers move +5% faster in Dark Age, +10% faster starting in Feudal Age
- [unit_cost] Stable Units cost -15/20% in Castle/Imperial Age

## Bohemians
- [building_cost] Blacksmiths and Universities cost -100 wood
- [free_or_auto_techs] Mining Camp technologies free
- [unique_techs] Hussite Reforms (Monks and Monastery technologies gold cost is replaced by food cost)
- [other_econ] Fervor and Sanctity affect Villagers
- [team_bonus_econ] (TEAM) Markets work +80% faster

## Britons
- [gather] Shepherds work +25% faster
- [building_cost] Town Centers cost -50% wood starting in Castle Age
- [team_bonus_econ] (TEAM) Archery Ranges work +10% faster

## Bulgarians
- [building_cost] Town Centers cost -50% stone
- [free_or_auto_techs] Militia-line upgrades free
- [other_econ] Blacksmith and Siege Workshop technologies cost -50% food
- [other_econ] Can build Krepost in Castle Age
- [team_bonus_econ] (TEAM) Blacksmiths work +80% faster

## Burgundians
- [unique_techs] Burgundian Vineyards (Farmers slowly generate gold in addition to food)
- [other_econ] Economic upgrades available one age earlier and cost -40% food
- [other_econ] Stable technologies cost -50%
- [team_bonus_econ] (TEAM) Relics generate food in addition to gold

## Burmese
- [free_or_auto_techs] Lumber Camp technologies free
- [other_econ] Monastery technologies cost -50%

## Byzantines
- [age_up] Advancing to Imperial Age costs -33%
- [unit_cost] Camel Riders, Skirmishers and Spearman-line cost -25%

## Celts
- [gather] Lumberjacks work +15% faster
- [other_econ] Livestock animals within Celt unit line of sight cannot be stolen
- [team_bonus_econ] (TEAM) Siege Workshops work +20% faster

## Chinese
- [start] Start with +3 Villagers, but -50 wood and -200 food
- [other_econ] Technologies cost -5/10/15% in Feudal/Castle/Imperial Age
- [other_econ] Town Centers +7 line of sight and provide +15 population space
- [team_bonus_econ] (TEAM) Farms +10% food

## Cumans
- [building_cost] Archery Ranges and Stables cost -75 wood
- [unique_techs] Steppe Husbandry (Scout Cavalry-line, Steppe Lancers and Cavalry Archers train +100% faster)
- [other_econ] One additional Town Center can be built in Feudal Age
- [other_econ] Siege Workshop and Battering Ram available in Feudal Age; Capped Ram available in Castle Age

## Danes
- [gather] Fishing Ships and Villagers drop off +5% food
- [other_econ] Loot 25% of the resource cost of each destroyed building
- [other_econ] Barracks and Siege Workshop upgrades cost -66% gold

## Dravidians
- [age_up] Receive +200 wood when advancing to the next Age
- [unit_cost] Siege Weapons cost -33% wood
- [other_econ] Fishermen and Fishing Ships carry +15
- [other_econ] Barracks technologies cost -50%
- [team_bonus_econ] (TEAM) Docks provide +5 population space

## Ethiopians
- [age_up] Receive +100 gold and +100 food when advancing to the next Age
- [free_or_auto_techs] Pikeman upgrade free

## Franks
- [gather] Foragers work +15% faster
- [building_cost] Castles cost -15/25% in Castle/Imperial Age
- [free_or_auto_techs] Mill technologies free
- [unique_techs] Chivalry (Stables work +40% faster)

## Georgians
- [start] Start with a Mule Cart
- [unique_techs] Aznauri Cavalry (Mounted Units take -20% population space)
- [other_econ] Fortified Churches provide Villagers in a 9 tiles radius with +10% work rate

## Goths
- [unit_cost] Infantry costs -15/20/25/30% in Dark/Feudal/Castle/Imperial Age
- [free_or_auto_techs] Loom is researched instantly
- [unique_techs] Perfusion (Barracks work +100% faster)
- [other_econ] Hunters carry +15; hunted animals last +20% longer
- [other_econ] +10 population space in Imperial Age
- [team_bonus_econ] (TEAM) Barracks work +20% faster

## Gurjaras
- [start] Start with 2 Forage Bushes
- [unique_techs] Kshatriyas (Military Units cost -25% food)
- [other_econ] Can garrison livestock in Mills to passively produce food
- [team_bonus_econ] (TEAM) Camel and Elephant Units train +25% faster

## Hindustanis
- [villager] Villagers cost -8/13/18/23% in Dark/Feudal/Castle/Imperial Age
- [unique_techs] Grand Trunk Road (All gold income +10% faster; Market trading fee reduced to 10%)

## Huns
- [start] Do not need houses, but start with -100 wood
- [unit_cost] Cavalry Archers cost -10/20% in Castle/Imperial Age
- [team_bonus_econ] (TEAM) Stables work +20% faster

## Incas
- [building_cost] Buildings cost -15% stone
- [unit_cost] Military Units cost -15/20/25/30% food in Dark/Feudal/Castle/Imperial Age
- [other_econ] Houses and Settlements provide +5 population space
- [other_econ] Villagers affected by Infantry Blacksmith upgrades starting in Castle Age

## Italians
- [age_up] Advancing to the next Age costs -15%
- [unit_cost] Gunpowder Units cost -20%
- [unit_cost] Fishing Ships cost -15%
- [unique_techs] Silk Road (Trade Units cost -50%)
- [other_econ] Dock and University technologies cost -25%

## Japanese
- [gather] Fishing Ships work +5/10/15/20% faster in Dark/Feudal/Castle/Imperial Age; +100% HP
- [building_cost] Mills, Lumber- and Mining Camps cost -50%

## Jurchens
- [other_econ] Meat of hunted and livestock animals doesn't decay
- [other_econ] Siege and Fortification upgrades cost -75% wood and research +100% faster

## Khitans
- [other_econ] Pastures replace Farms
- [other_econ] Skirmishers, Spearman-, and Scout Cavalry-line train and upgrade +15% faster

## Khmer
- [other_econ] No buildings required to advance to the next Age or to unlock other buildings
- [other_econ] Farmers don't require Mills or Town Centers to drop off food
- [other_econ] Villagers can garrison in Houses

## Koreans
- [gather] Stone miners work +20% faster
- [unit_cost] Ranged Soldiers and Infantry cost -50% wood
- [unit_cost] Warships cost -20% wood

## Lithuanians
- [other_econ] Each Town Center provides +100 food

## Magyars
- [unit_cost] Scout Cavalry-line costs -15%
- [other_econ] Villagers defeat wolves with one strike
- [other_econ] Melee attack upgrades free
- [team_bonus_econ] (TEAM) Mounted Archers train +25% faster

## Malay
- [age_up] Advancing to the next Age is +66% faster
- [other_econ] Fish Traps cost -33% and provide +200% food

## Malians
- [gather] Villagers drop off +10% more gold
- [building_cost] Buildings cost -15% wood

## Mapuche
- [gather] Foragers drop off +25% food
- [other_econ] Settlements can train Spearman-line and Skirmishers
- [other_econ] Mounted Units generate +3 gold when defeating military units

## Mayans
- [start] Start with +1 Villager, but -50 food
- [unit_cost] Foot Archers cost -10/20/30% in Feudal/Castle/Imperial Age
- [other_econ] Resources last +15% longer

## Mongols
- [gather] Hunters work +40% faster

## Muisca
- [building_cost] Settlements cost -33% and heal nearby units
- [age_up] Advancing to the next Age costs -50% gold
- [free_or_auto_techs] Caravan, Guilds free
- [other_econ] Natural gold sources last +15% longer

## Persians
- [start] Start with +50 wood and +50 food
- [production_speed] Town Centers and Docks +100% HP and work +5/10/15/20% faster in Dark/Feudal/Castle/Imperial Age
- [unique_techs] Kamandaran (Archer-line gold cost replaced by additional wood cost)
- [other_econ] Can build Caravanserai in Imperial Age

## Poles
- [other_econ] Folwark replaces Mill
- [other_econ] Villagers regenerate 10/15/20 HP in Feudal/Castle/Imperial Age
- [other_econ] Stone Miners generate gold in addition to stone
- [other_econ] Bloodlines and Scout Cavalry-line upgrades cost -50% food

## Portuguese
- [unit_cost] All units cost -20% gold
- [other_econ] Foragers generate wood in addition to food
- [other_econ] Can build Feitoria in Imperial Age
- [team_bonus_econ] (TEAM) Technologies research +25% faster

## Romans
- [gather] Villagers gather, build, and repair +5% faster

## Saracens
- [building_cost] Market trading fee only 5%; Markets cost -100 wood

## Saxons
- [unit_cost] Foot Soldiers cost -5% per Town Center or Castle controlled (maximum -20%)
- [other_econ] Mills, Lumber- and Mining Camps provide +35 food and +10 stone when built

## Shu
- [other_econ] Lumberjacks generate food in addition to wood
- [other_econ] Archery Unit technologies at the Archery Range and Blacksmith cost -25%

## Sicilians
- [start] Start with +100 stone
- [other_econ] Farm upgrades provide +125% additional food
- [other_econ] Can build Donjon in Dark Age, replaces Watch Tower-line
- [other_econ] Fortifications built +50% faster; Town Centers built +100% faster

## Slavs
- [gather] Farmers work +15% faster
- [unit_cost] Siege Workshop Units cost -15%
- [free_or_auto_techs] Arson, Gambesons free
- [team_bonus_econ] (TEAM) Military buildings (except Castles) provide +5 population space

## Spanish
- [other_econ] Builders work +30% faster
- [other_econ] Receive +20 gold for each technology researched
- [other_econ] Blacksmith upgrades cost no gold
- [team_bonus_econ] (TEAM) Trade Units generate +25% gold

## Tatars
- [free_or_auto_techs] Thumb Ring, Parthian Tactics free
- [other_econ] Livestock animals last +50% longer
- [other_econ] New Town Centers spawn 2 Sheep starting in Castle Age

## Teutons
- [building_cost] Farms cost -40%
- [free_or_auto_techs] Murder Holes, Herbal Medicine free

## Tupi
- [start] Start with +25 of each resource
- [other_econ] Villagers can garrison in Settlements
- [other_econ] Fallen units return 15% of their cost
- [other_econ] Archery Range and Barracks upgrades cost -50% food

## Turks
- [gather] Gold miners work +25% faster
- [free_or_auto_techs] Chemistry free; Gunpowder technologies costs -50%
- [free_or_auto_techs] Scout Cavalry-line +1 pierce armor and upgrades free
- [team_bonus_econ] (TEAM) Gunpowder Units train +25% faster

## Varangians
- [other_econ] Shepherding, fishing, and hunting also generate gold
- [other_econ] Bloodlines and Caravan effects +50%

## Vietnamese
- [free_or_auto_techs] Conscription free
- [unique_techs] Paper Money (Lumberjacks slowly generate gold in addition to wood)
- [other_econ] Economic upgrades cost no wood and research +100% faster

## Vikings
- [unit_cost] Warships cost -10/15/20% in Feudal/Castle/Imperial Age
- [free_or_auto_techs] Wheelbarrow, Hand Cart free
- [team_bonus_econ] (TEAM) Docks cost -15%

## Wei
- [unique_techs] Tuntian (Soldiers passively produce food)
- [other_econ] Receive one free Villager for each economic upgrade researched

## Wu
- [other_econ] Military production buildings and Docks provide +55 food when built
- [team_bonus_econ] (TEAM) Houses built +100% faster
