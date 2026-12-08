# AoE2 DE game constants - sourced values only

Retrieved 2026-12-07. Primary source: Age of Empires Wiki (Fandom) wikitext via its MediaWiki API (`https://ageofempires.fandom.com/api.php?action=parse&prop=wikitext&page=<Title>`). Wiki pages are community-edited and some mix game versions, so "confidence" is about whether the number is consistent and unambiguous, not about verification against game files. I did NOT read game data files (e.g. SiegeEngineers/aoe2techtree data.json), so none of this is cross-checked against the game.

| Item | Value | Source URL | Confidence |
|---|---|---|---|
| Villager train time | 25 s (Town Center) | https://ageofempires.fandom.com/wiki/Villager_(Age_of_Empires_II) (infobox `Time = 25 seconds`) | High |
| House cost / pop | 25 wood (30 before The Forgotten); +5 pop; build time 25 s | https://ageofempires.fandom.com/wiki/House_(Age_of_Empires_II) | Medium-high (infobox) |
| Town Center pop | +5 pop; garrison 15; build 150 s | https://ageofempires.fandom.com/wiki/Town_Center_(Age_of_Empires_II) | High |
| TC arrow / lure mechanics | TC fires arrows only when garrisoned (villagers/archer units; TC fires point-blank without Murder Holes). "Lure": one villager shoots the boar once and runs to the TC where >=4 other villagers wait. Advanced lure: let TC shoot, e.g. 3 shots with 4 vils or 2 shots with 4-5 vils; in DE an arrow-killed boar still gives food. Boar attack 7 (+3 vs cavalry, +4 vs shock infantry, +8 vs camels), 75 HP, walk 0.8 / run 0.96. Wiki recommends Loom before luring. | https://ageofempires.fandom.com/wiki/Boar ; https://ageofempires.fandom.com/wiki/Town_Center_(Age_of_Empires_II) | Medium (text description). Wiki says villagers only; I did not verify the arrow count/damage. |
| Time a villager spends luring a boar | NOT FOUND in any source read (no seconds figure). Steam thread (https://steamcommunity.com/app/221380/discussions/0/135511027317718466/) says in DE one arrow is enough to make the boar follow (HD needed two) and that delaying Loom saves ~25 s; no lure duration. | n/a | Not found |
| Food: sheep | 100 food (Arabia: 8 sheep = 800; 150 each for cows) | https://ageofempires.fandom.com/wiki/Arabia (resource table); https://ageofempires.fandom.com/wiki/Sheep (`Amount = 100`) | High |
| Food: boar | 340 food (Arabia: 2 boars = 680). Same page text also says "300" in the prose and "400" for Retold/other - conflict, infobox + Arabia table say 340 | https://ageofempires.fandom.com/wiki/Boar ; https://ageofempires.fandom.com/wiki/Arabia | Medium-high (340 in infobox and Arabia table; 300 in prose) |
| Food: deer | 140 food in AoE2 (page infobox values 150 / 140 / 200 belong to different games; AoE2 text: "the Deer contains 140") | https://ageofempires.fandom.com/wiki/Deer | Medium |
| Food: berry (forage) bush | 125 food per bush, 6 bushes in Arabia = 750 | https://ageofempires.fandom.com/wiki/Berry_Bush ; https://ageofempires.fandom.com/wiki/Arabia | Medium - the same Berry Bush page shows 150 in other infoboxes (other games); the AoE2 text says 125 |
| Arabia starting food near TC (per player) | 8 sheep (or 7 cows), 2 boars (or 2 elephants), 2-4 deer (or 6-8 chickens), 6 forage bushes; 1x 7-tile gold, 2x 4-tile gold (or per the table 1x7 + 2x4... see note), 1x 5-tile stone + 1x 4-tile stone (350 stone each, 800 gold each) | https://ageofempires.fandom.com/wiki/Arabia | Medium: the page's info panel lists "Gold: 7-tile: 1, 5-tile: 2" while its resource table says "1 7-tile + 2 4-tile gold mines"; internal conflict. 800 gold per mine in the table. |
| Gather rate: wood (trees) | 0.39 /s = 23.4 /min; carry 10 | https://ageofempires.fandom.com/wiki/Villager_(Age_of_Empires_II) (Gathering rates table) | Medium-high |
| Gather rate: gold (mine) | 0.38 /s = 22.8 /min; carry 10 | same | Medium-high |
| Gather rate: stone | 0.36 /s = 21.6 /min; carry 10 | same | Medium-high |
| Gather rate: berries (forage) | 0.31 /s = 18.6 /min; carry 10 | same (and Berry Bush page) | Medium-high |
| Gather rate: sheep (herdables) | 0.33 /s = 19.8 /min; carry 10 | same | Medium-high |
| Gather rate: boar / deer (hunt) | 0.41 /s = 24.6 /min; carry 35 (single "Huntables" row, no separate boar vs deer rate) | same | Medium-high |
| Gather rate: farm | 0.32 /s = 19.2 /min effective (technical 0.53 /s; the farm regrows 0.4 /s stockpiled up to 15 food) ; carry 10 | same (footnote) | Medium |
| Carry capacity | 10 for wood/gold/stone/berries/sheep/farm; 35 for huntables | same | Medium-high |
| Villager walk speed | 0.8 (tiles/s; wiki infobox just says "Speed = 0.8") | https://ageofempires.fandom.com/wiki/Villager_(Age_of_Empires_II) | Medium (unit not stated on the page excerpt I read) |
| Farm cost / build time / food | cost 60 wood, build 15 s (needs Mill). Food per farm and villagers per farm: NOT READ / NOT FOUND in my pulls | https://ageofempires.fandom.com/wiki/Farm_(Age_of_Empires_II) | Cost/time medium; food-per-farm not found |
| Wood from straggler trees near TC | 125 wood per straggler tree in AoE2 DE (100 per forest tree). Number of straggler trees near a TC: NOT FOUND (a Fextralife page says "0 to 4 per pile, nearest 5 tiles", unverified: https://ageofempires2.wiki.fextralife.com/Arabia) | https://ageofempires.fandom.com/wiki/Tree | Medium for 125/tree; count not found |
| Feudal Age requirements | Any two of: Barracks, Mill, Lumber Camp, Mining Camp, Dock, Mule Cart (Folwark counts for Mill) - or a single Settlement | https://ageofempires.fandom.com/wiki/Feudal_Age_(Age_of_Empires_II) | High |
| Feudal Age cost / time | 500 food; 130 s research | same | High (infobox) |
| Castle Age requirements | Two of: Archery Range, Stable, Market, Blacksmith (Siege Workshop for Cumans only) | https://ageofempires.fandom.com/wiki/Castle_Age_(Age_of_Empires_II) | High |
| Castle Age cost / time | 800 food + 200 gold; 160 s research | same | High (infobox) |
| Loom | not extracted (page lookup returned no infobox lines) | n/a | Not found |
| Build time: house | 25 s | House page above | Medium-high |
| Build time: lumber camp / mill / mining camp | 35 s each; cost 100 wood each | https://ageofempires.fandom.com/wiki/Lumber_Camp_(Age_of_Empires_II) (+ Mill, Mining Camp pages, same URL pattern) | High |
| Build time: barracks | 50 s; 175 wood | https://ageofempires.fandom.com/wiki/Barracks_(Age_of_Empires_II) | High |
| Build time: farm | 15 s; 60 wood | Farm page above | Medium-high |
| All build times are for a single villager | The infobox does not say, but it is the standard AoE2 convention; multi-builder speedup is not described in the pages I read. | n/a | Not verified |

## Conflicts between sources
- Boar food: 340 (infobox + Arabia table) vs 300 (page prose) vs 400 (elephants/other).
- Berry bush: 125 (AoE2 text) vs 150 (other-game infoboxes on the same page). Deer: 140 (AoE2 text) vs 150 / 200 (other games).
- Arabia gold: the page's info panel (7-tile x1, 5-tile x2) vs resource table (1x7-tile + 2x4-tile). Not resolved.
- Villager walk speed is only given as the bare number 0.8.
- Pop labels for the same named build differ between aoe2coach.net and aoebuddy.com (see build_orders.json `_meta.source_caveats`).

## Benchmarks: Feudal / Castle click and arrival (standard / pro)
Only values written on a build page are listed; none of these come from replay statistics.
- Feudal ARRIVAL per build page ("perfect landing time"), by Feudal-click villager count: 16v 7:35 (Khmer scout rush) / 8:00 (Georgian scout rush); 17v 8:25 (Hera anti-lame fast-up; Japanese MAA); 18v 8:50 (Hera Feudal drush; scouts; modern MAA; Ethiopian archers); 19v 9:15 (1-range archers; Romans MAA); 20v 8:25 (Chinese); 21+1 9:40 (Portuguese); 22+2 10:30 (Jurchens FC); 23+2 10:30; 25+2 11:20; 25+4 11:45; 26+2 12:10; 27+2 12:35; 28+2+2 12:35.
- Castle ARRIVAL per build page: 23+2 14:00; 22+2 Jurchens 14:00; 25+2 14:50; 26+2 15:40 ; 27+2 drush FC 16:05; 25+4 16:05; 28+2+2 Turk 16:05; Portuguese monk 13:10; Ethiopian 2-range archers 19:00.
- Click times are not given. Derived (not stated): click = arrival - Feudal research time 130 s; Castle click = arrival - 160 s.
- Generic ranges quoted by aoevolve.com (low-quality aggregator, https://aoevolve.com/build-orders/cheat-sheet/): Feudal click 20-23 pop, Fast Castle 26-28 pop, Castle ~16:00. Low confidence - likely not a primary source.
- No pro-level (replay) stats were found; aoe2insights.com has "Pro" analysis but no public benchmark tables were readable.
