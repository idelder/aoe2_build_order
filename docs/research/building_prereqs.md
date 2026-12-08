# AoE2 DE building prerequisites

Sources (retrieved via MediaWiki API `ageofempires.fandom.com/api.php?action=parse` for pages `<Name>_(Age_of_Empires_II)`; Liquipedia returned HTTP 403 to fetch, only a search snippet was seen):
- Official: https://www.ageofempires.com/learn-to-play/advancing-aoe2/
- https://ageofempires.fandom.com/wiki/House_(Age_of_Empires_II), /Mill_, /Farm_, /Barracks_, /Archery_Range_, /Stable_, /Blacksmith_, /Market_, /Siege_Workshop_, /Stone_Wall_, /Gate_, /Watch_Tower_, /Guard_Tower_, /Keep_, /Outpost_, /Palisade_Wall_ (all with suffix `_(Age_of_Empires_II)`)
- https://ageofempires.fandom.com/wiki/Krepost, /Donjon, /Mule_Cart, /Feitoria, /Fortified_Church, /Folwark, /Settlement, /Pasture, /Caravanserai_(Age_of_Empires_II), /Harbor_(Age_of_Empires_II)
- https://ageofempires.fandom.com/wiki/Feudal_Age_(Age_of_Empires_II), /Castle_Age_(...), /Imperial_Age_(...)
- Liquipedia snippet only: https://liquipedia.net/ageofempires/Feudal_Age

"Age" = infobox `Age` field (age at which the building becomes available). "Requires" = infobox `Requires` field; blank = none stated.

## Building table

| Building | Age | Other building required | Notes / source |
|---|---|---|---|
| House | Dark | none | fandom House page |
| Mill | Dark | none | |
| Lumber Camp | Dark | none | |
| Mining Camp | Dark | none | |
| Farm | Dark | Mill (or Settlement; Folwark for Poles) | fandom Farm: `Requires = Mill / Settlement / Folwark (Poles only)`; official page: "To construct farms, you first must have constructed a Mill" |
| Barracks | Dark | none | |
| Dock | Dark | none | |
| Archery Range | Feudal | Barracks (or Donjon, Sicilians only) | fandom Archery Range / Stable infobox; official page confirms Barracks |
| Stable | Feudal | Barracks (or Donjon, Sicilians only) | same |
| Blacksmith | Feudal | none | |
| Market | Feudal | Mill (or Folwark, Poles; or Settlement, Inca/Mapuche/Muisca/Tupi) | fandom Market infobox. Note: official page does NOT state a Mill prerequisite for Market; only fandom does |
| Siege Workshop | Castle | Blacksmith | fandom + official page. Cumans: available Feudal Age (civ help text) |
| University | Castle | none (Castle Age only) | |
| Monastery | Castle | none (Castle Age only) | fandom Monastery: "does not have any prerequisites other than the player being in the Castle Age" |
| Castle | Castle | none | |
| Town Center (extra) | Castle (standard) | none | fandom Town_Center infobox `Age` says Dark (starting TC); Castle Age is stated indirectly (Feudal Age page: Cumans can build a 2nd TC in Feudal, "120 more [seconds] than the standard Castle Age Town Center"). Dedicated page text for the Castle-Age requirement was not directly quoted - minor ambiguity |
| Outpost | Dark | none | |
| Palisade Wall | Dark | none | |
| Stone Wall | Feudal | none | |
| Gate | Feudal | none (built into existing walls) | |
| Watch Tower | Feudal | none | |
| Guard Tower | Castle | Watch Tower (upgrade, not a separate build) | fandom lists Age=Castle. It is a tech upgrade of Watch Tower - from the infobox `Upgrade` line; building-level prerequisite not otherwise stated |
| Keep | Imperial | Guard Tower upgrade (as above) | fandom Age=Imperial |
| Krepost (Bulgarians) | Castle | none stated | fandom Krepost: Age=Castle |
| Donjon (Sicilians) | Dark (since update 141935; previously Feudal) | none stated | fandom Donjon. Counts like a Barracks to unlock Archery Range/Stable; does NOT count toward age-up building requirements |
| Folwark (Poles) | Dark | none | replaces Mill; Farms/Market prerequisite substitute |
| Mule Cart (Armenians, Georgians) | Dark | none | built by Villagers; counts for Feudal requirement; Georgians start with one |
| Feitoria (Portuguese) | Imperial | none stated; costs 20 pop | |
| Settlement (Inca/Mapuche/Muisca/Tupi) | Dark | none | counts as TWO buildings for Feudal Age |
| Fortified Church (Armenians, Georgians) | Castle | none stated | Monastery replacement |
| Caravanserai (Hindustanis; Persians since The Mountain Royals) | Imperial | none stated | |
| Harbor | Castle | Thalassocracy (Malay tech) | |
| Fish Trap | Feudal | none | |
| Pasture (Khitans) | Dark | none stated | replaces Farm |

## Age advancement

| To reach | Cost (official) | Buildings required |
|---|---|---|
| Feudal | 500 food | ANY TWO of: Barracks, Mill (Folwark for Poles), Lumber Camp, Mining Camp, Dock, Mule Cart; or a single Settlement (counts as two). (fandom Feudal Age infobox). Official page example: Lumber Camp + Mill. Liquipedia snippet: Barracks, Dock, Lumber Camp, Mill, Mining Camp |
| Castle | 800 food, 200 gold | TWO of: Archery Range, Stable, Market, Blacksmith (+ Siege Workshop for Cumans). (fandom Castle Age infobox) Official example: Blacksmith + Stable |
| Imperial | 1000 food, 800 gold | TWO of: Monastery (Fortified Church for Armenians/Georgians), University, Siege Workshop; OR ONE Castle (Krepost counts as a Castle for Bulgarians only). (fandom Imperial Age infobox; official page "The Castle Exception") |

Donjon and Watch/Guard/Keep towers do NOT count toward any age-up requirement (fandom Donjon page).

### Civ exceptions found
- Khmer: no buildings required to advance to Feudal or Imperial (fandom Feudal/Imperial Age pages); in-game text: "No buildings required to advance to the next Age or to unlock other buildings". Castle Age page has no explicit Khmer line - assumed same (inferred from in-game text).
- Poles: Folwark replaces Mill (counts in the Feudal list as "Mill / Folwark"; also substitutes for Farm/Market prerequisite).
- Armenians/Georgians: Mule Cart counts for Feudal; Fortified Church replaces Monastery for the Imperial requirement.
- Bulgarians: Krepost counts as the single Castle for Imperial.
- Cumans: Siege Workshop counts toward the Castle Age requirement (available in Feudal).
- Sicilians: Donjon can replace Barracks to unlock Archery Range/Stable.
- South American civs (Inca, Mapuche, Muisca, Tupi): Settlement = two Dark Age buildings; replaces Mill as prerequisite for Farm/Market.
- Burgundians: NOT a building-prerequisite exception - economic techs one age earlier only (fandom Feudal Age page).
- Malians: no building-prerequisite exception found in any fetched source (searched the Feudal/Castle/Imperial pages; Malians appear only for "Buildings cost -15% wood" etc.). The user's premise could not be verified.
- Muisca: age-up discount (not a prerequisite).
