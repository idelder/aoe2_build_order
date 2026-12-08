"""Builds civ_bonuses.json. Curated schema entries; every entry's 'raw' is the exact
bullet text pulled from the AoE2 in-game civ help string shipped in aoe2techtree data
(data/data.json + data/locales_en.json). Keys are asserted to exist in that text."""
import json, re, collections
D = r'd:\aoe2_build_order\data'
d = json.load(open(D + r'\data.json', encoding='utf8'))
loc = json.load(open(D + r'\locales_en.json', encoding='utf8'))

HELP = {}
for k, c in d['civs'].items():
    t = loc[str(c['help_string_id'])].replace('<br>\n', '\n')
    t = re.sub(r'<[^>]+>', '', t).replace('\ufffd', '').replace('\u2022', '')
    t = re.sub(r'/\s*\n\s*', '/', t)
    HELP[k] = [x.strip() for x in t.split('\n') if x.strip()]
TECH = {}
for tid, t in d['data']['Tech'].items():
    n = loc.get(str(t.get('LanguageNameId')))
    if n: TECH.setdefault(n.strip(), t)

def R(civ, key):
    m = [l for l in HELP[civ] if key in l]
    assert m, (civ, key)
    return m[0]

S = {}
def civ(name, **kw): S[name] = kw

civ('Armenians',
    bc=[('Mule Carts cost', 'mule_cart', 'all', 0.75, 'dark')],
    oe=['Mule Cart technology'])
civ('Aztecs',
    start=dict(key='Start with +50 gold', gold=50),
    vil=dict(key='Villagers carry +3', carry_capacity=3),
    ps=[('Military Units train', 'military_production', 1.15, 'dark')])
civ('Bengalis',
    oe=['Town Centers spawn 2 Villagers'],
    ut=['Mahayana'],
    team=['Trade Units generate'])
civ('Berbers',
    vil=dict(key='Villagers move', walk_speed_multiplier=1.10, notes='+5% in Dark Age, +10% from Feudal Age'),
    uc=[('Stable Units cost', 'stable_units', 0.85, 'all', 'castle'), ('Stable Units cost', 'stable_units', 0.80, 'all', 'imperial')])
civ('Bohemians',
    free=[('Mining Camp technologies free', 'Gold/Stone Mining + Shaft Mining techs', 'free', 'any')],
    bc=[('Blacksmiths and Universities', 'blacksmith|university', 'wood', None, 'dark')],
    oe=['Fervor and Sanctity affect Villagers'],
    ut=['Hussite Reforms'],
    team=['Markets work'])
civ('Britons',
    gather=[('Shepherds work', 'sheep', 1.25, 'dark', 'shepherds')],
    bc=[('Town Centers cost', 'town_center', 'wood', 0.5, 'castle')],
    team=['Archery Ranges work'])
civ('Bulgarians',
    free=[('Militia-line upgrades free', 'Man-at-Arms/Long Swordsman/Two-Handed Swordsman/Champion', 'free', 'any')],
    bc=[('Town Centers cost', 'town_center', 'stone', 0.5, None)],
    oe=['Blacksmith and Siege Workshop technologies', 'Can build Krepost'],
    team=['Blacksmiths work'])
civ('Burgundians',
    oe=['Economic upgrades available one age earlier', 'Stable technologies cost'],
    ut=['Burgundian Vineyards'],
    team=['Relics generate food'])
civ('Burmese',
    free=[('Lumber Camp technologies free', 'Double-Bit Axe/Bow Saw/Two-Man Saw', 'free', 'any')],
    oe=['Monastery technologies cost'])
civ('Byzantines',
    age_up=dict(key='Advancing to Imperial Age costs', cost_multiplier_by_resource={'food': 0.67, 'gold': 0.67}, notes='Imperial Age only; -33% (source does not specify resources; applied to both)'),
    uc=[('Camel Riders, Skirmishers and Spearman-line cost', 'camel_rider|skirmisher|spearman_line', 0.75, 'all', 'dark')])
civ('Celts',
    gather=[('Lumberjacks work', 'wood', 1.15, 'dark', '')],
    oe=['Livestock animals within Celt'],
    team=['Siege Workshops work'])
civ('Chinese',
    start=dict(key='Start with +3 Villagers', food=-200, wood=-50, extra_villagers=3),
    oe=['Technologies cost -5/10/15%', 'Town Centers +7 line of sight'],
    team=['Farms +10% food'])
civ('Cumans',
    bc=[('Archery Ranges and Stables cost', 'archery_range|stable', 'wood', None, 'dark')],
    oe=['One additional Town Center', 'Siege Workshop and Battering Ram available in Feudal'],
    ut=['Steppe Husbandry'])
civ('Danes',
    gather=[('Fishing Ships and Villagers drop off', 'all_food', 1.05, 'dark', 'drop-off bonus')],
    oe=['Loot 25%', 'Barracks and Siege Workshop upgrades cost'])
civ('Dravidians',
    age_up=dict(key='Receive +200 wood when advancing', notes='+200 wood on each age advance'),
    uc=[('Siege Weapons cost', 'siege_weapons', 0.67, 'wood', 'dark')],
    oe=['Fishermen and Fishing Ships carry +15', 'Barracks technologies cost'],
    team=['Docks provide +5 population'])
civ('Ethiopians',
    age_up=dict(key='Receive +100 gold and +100 food', notes='+100 food and +100 gold each age advance (refund-style, not a discount)'),
    free=[('Pikeman upgrade free', 'Pikeman', 'free', 'any')])
civ('Franks',
    gather=[('Foragers work', 'berries', 1.15, 'dark', '"Foragers" = berry gatherers')],
    bc=[('Castles cost', 'castle', 'all', 0.85, 'castle'), ('Castles cost', 'castle', 'all', 0.75, 'imperial')],
    free=[('Mill technologies free', 'Horse Collar/Heavy Plow/Crop Rotation', 'free', 'any')],
    ut=['Chivalry'])
civ('Georgians',
    start=dict(key='Start with a Mule Cart', notes='Starts with a Mule Cart (drop-off building)'),
    oe=['Fortified Churches provide Villagers'],
    ut=['Aznauri Cavalry'])
civ('Goths',
    free=[('Loom is researched instantly', 'Loom', 'free', 'dark')],
    uc=[('Infantry costs', 'infantry', 0.85, 'all', 'dark'), ('Infantry costs', 'infantry', 0.80, 'all', 'feudal'),
        ('Infantry costs', 'infantry', 0.75, 'all', 'castle'), ('Infantry costs', 'infantry', 0.70, 'all', 'imperial')],
    oe=['Hunters carry +15', '+10 population space'],
    ut=['Perfusion'],
    team=['Barracks work'])
civ('Gurjaras',
    start=dict(key='Start with 2 Forage Bushes', notes='2 extra forage bushes'),
    oe=['Can garrison livestock in Mills'],
    ut=['Kshatriyas'],
    team=['Camel and Elephant Units train'])
civ('Hindustanis',
    vil=dict(key='Villagers cost', cost_multiplier=None, cost_multiplier_by_age={'dark': 0.92, 'feudal': 0.87, 'castle': 0.82, 'imperial': 0.77}),
    ut=['Grand Trunk Road'])
civ('Huns',
    start=dict(key='Do not need houses', wood=-100, notes='No houses needed; starts with -100 wood'),
    uc=[('Cavalry Archers cost', 'cavalry_archer', 0.90, 'all', 'castle'), ('Cavalry Archers cost', 'cavalry_archer', 0.80, 'all', 'imperial')],
    team=['Stables work'])
civ('Incas',
    bc=[('Buildings cost -15% stone', 'all', 'stone', 0.85, 'dark')],
    uc=[('Military Units cost', 'military', 0.85, 'food', 'dark'), ('Military Units cost', 'military', 0.80, 'food', 'feudal'),
        ('Military Units cost', 'military', 0.75, 'food', 'castle'), ('Military Units cost', 'military', 0.70, 'food', 'imperial')],
    oe=['Houses and Settlements provide +5', 'Villagers affected by Infantry Blacksmith'])
civ('Italians',
    age_up=dict(key='Advancing to the next Age costs', cost_multiplier_by_resource={'food': 0.85, 'gold': 0.85}, notes='all ages; -15%'),
    uc=[('Gunpowder Units cost', 'gunpowder', 0.80, 'all', 'imperial'), ('Fishing Ships cost', 'fishing_ship', 0.85, 'all', 'dark')],
    oe=['Dock and University technologies'],
    ut=['Silk Road'])
civ('Japanese',
    bc=[('Mills, Lumber- and Mining Camps cost', 'mill|lumber_camp|mining_camp', 'all', 0.5, 'dark')],
    gather=[('Fishing Ships work', 'fish', 1.05, 'dark', 'fishing ships; +10%/+15%/+20% in Feudal/Castle/Imperial')])
civ('Jurchens',
    oe=["Meat of hunted and livestock animals doesn't decay", 'Siege and Fortification upgrades'])
civ('Khitans',
    oe=['Pastures replace Farms', 'Skirmishers, Spearman-, and Scout Cavalry-line train'])
civ('Khmer',
    oe=['No buildings required', "Farmers don't require Mills", 'Villagers can garrison in Houses'])
civ('Koreans',
    gather=[('Stone miners work', 'stone', 1.20, 'dark', '')],
    uc=[('Ranged Soldiers and Infantry cost', 'ranged_soldiers|infantry', 0.5, 'wood', 'dark'), ('Warships cost', 'warships', 0.8, 'wood', 'dark')])
civ('Lithuanians',
    oe=['Each Town Center provides +100 food'])
civ('Magyars',
    uc=[('Scout Cavalry-line costs', 'scout_cavalry_line', 0.85, 'all', 'dark')],
    oe=['Villagers defeat wolves with one strike', 'Melee attack upgrades free'],
    team=['Mounted Archers train'])
civ('Malay',
    age_up=dict(key='Advancing to the next Age is', time_multiplier=round(1/1.66, 3), notes='"+66% faster" -> research time x1/1.66 ~ 0.60'),
    oe=['Fish Traps cost'])
civ('Malians',
    bc=[('Buildings cost -15% wood', 'all', 'wood', 0.85, 'dark')],
    gather=[('Villagers drop off +10% more gold', 'gold', 1.10, 'dark', 'drop-off bonus')])
civ('Mapuche',
    gather=[('Foragers drop off +25% food', 'berries', 1.25, 'dark', 'drop-off bonus for foragers')],
    oe=['Settlements can train', 'Mounted Units generate +3 gold'])
civ('Mayans',
    start=dict(key='Start with +1 Villager', food=-50, extra_villagers=1),
    uc=[('Foot Archers cost', 'foot_archer', 0.9, 'all', 'feudal'), ('Foot Archers cost', 'foot_archer', 0.8, 'all', 'castle'), ('Foot Archers cost', 'foot_archer', 0.7, 'all', 'imperial')],
    oe=['Resources last +15% longer'])
civ('Mongols',
    gather=[('Hunters work', 'boar_deer_hunt', 1.40, 'dark', '"Hunters" - source does not enumerate which animals')])
civ('Muisca',
    age_up=dict(key='Advancing to the next Age costs', cost_multiplier_by_resource={'gold': 0.5}, notes='-50% gold. Source help text says "next Age"; fandom Imperial Age page lists it under Imperial Age -- verify which ages'),
    bc=[('Settlements cost', 'settlement', 'all', 0.67, 'dark')],
    free=[('Caravan, Guilds free', 'Caravan/Guilds', 'free', 'any')],
    oe=['Natural gold sources last'])
civ('Persians',
    start=dict(key='Start with +50 wood and +50 food', food=50, wood=50),
    ps=[('Town Centers and Docks', 'town_center|dock', 1.05, 'dark'), ('Town Centers and Docks', 'town_center|dock', 1.10, 'feudal'),
        ('Town Centers and Docks', 'town_center|dock', 1.15, 'castle'), ('Town Centers and Docks', 'town_center|dock', 1.20, 'imperial')],
    oe=['Can build Caravanserai'],
    ut=['Kamandaran'])
civ('Poles',
    oe=['Folwark replaces Mill', 'Villagers regenerate', 'Stone Miners generate gold', 'Bloodlines and Scout Cavalry-line upgrades'])
civ('Portuguese',
    uc=[('All units cost -20% gold', 'all', 0.8, 'gold', 'dark')],
    oe=['Foragers generate wood', 'Can build Feitoria'],
    team=['Technologies research'])
civ('Romans',
    gather=[('Villagers gather, build, and repair', 'all', 1.05, 'dark', 'also build/repair +5%')])
civ('Saracens',
    bc=[('Markets cost -100 wood', 'market', 'wood', None, 'dark')],
    oe=['Market trading fee only 5%'])
civ('Saxons',
    uc=[('Foot Soldiers cost -5% per Town Center', 'foot_soldiers', 'up to 0.80', 'all', 'dark')],
    oe=['Mills, Lumber- and Mining Camps provide +35 food'])
civ('Shu',
    oe=['Lumberjacks generate food', 'Archery Unit technologies'])
civ('Sicilians',
    start=dict(key='Start with +100 stone', stone=100),
    oe=['Farm upgrades provide +125%', 'Can build Donjon in Dark Age', 'Town Centers built +100% faster'])
civ('Slavs',
    gather=[('Farmers work', 'farm', 1.15, 'dark', '')],
    free=[('Arson, Gambesons free', 'Arson, Gambesons', 'free', 'any')],
    uc=[('Siege Workshop Units cost', 'siege_workshop_units', 0.85, 'all', 'dark')],
    team=['Military buildings (except Castles)'])
civ('Spanish',
    oe=['Builders work +30% faster', 'Receive +20 gold for each technology', 'Blacksmith upgrades cost no gold'],
    team=['Trade Units generate'])
civ('Tatars',
    free=[('Thumb Ring, Parthian Tactics free', 'Thumb Ring, Parthian Tactics', 'free', 'any')],
    oe=['Livestock animals last +50%', 'New Town Centers spawn 2 Sheep'])
civ('Teutons',
    bc=[('Farms cost -40%', 'farm', 'wood', 0.6, 'dark')],
    free=[('Murder Holes, Herbal Medicine free', 'Murder Holes, Herbal Medicine', 'free', 'any')])
civ('Tupi',
    start=dict(key='Start with +25 of each', food=25, wood=25, gold=25, stone=25),
    oe=['Villagers can garrison in Settlements', 'Fallen units return 15%', 'Archery Range and Barracks upgrades'])
civ('Turks',
    gather=[('Gold miners work', 'gold', 1.25, 'dark', '')],
    free=[('Chemistry free', 'Chemistry', 'free', 'any'), ('Scout Cavalry-line +1 pierce armor and upgrades free', 'Scout Cavalry upgrades (Light Cavalry, Hussar)', 'free', 'any')],
    oe=['Chemistry free; Gunpowder technologies'],
    team=['Gunpowder Units train'])
civ('Varangians',
    oe=['Shepherding, fishing, and hunting also generate gold', 'Bloodlines and Caravan effects'])
civ('Vietnamese',
    free=[('Conscription free', 'Conscription', 'free', 'any')],
    oe=['Economic upgrades cost no wood'],
    ut=['Paper Money'])
civ('Vikings',
    free=[('Wheelbarrow, Hand Cart free', 'Wheelbarrow, Hand Cart', 'free', 'any')],
    uc=[('Warships cost', 'warships', 0.9, 'all', 'feudal'), ('Warships cost', 'warships', 0.85, 'all', 'castle'), ('Warships cost', 'warships', 0.8, 'all', 'imperial')],
    team=['Docks cost'])
civ('Wei',
    oe=['Receive one free Villager for each economic upgrade'],
    ut=['Tuntian'])
civ('Wu',
    oe=['Military production buildings and Docks provide +55 food'],
    team=['Houses built +100% faster'])

def ut_entry(civname, name, idx):
    t = TECH.get(name)
    line = [l for l in HELP[civname] if l.startswith(name)]
    if not t: return dict(name=name, age='castle' if idx == 0 else 'imperial', age_basis='order of listing in in-game help (Castle then Imperial) - inferred', cost=None, cost_note='cost not present in aoe2techtree data for this tech - not filled', effect=line[0][len(name):].strip(' ()') if line else None, raw=line[0] if line else None)
    cost = {k.lower(): v for k, v in t.get('Cost', {}).items()}
    return dict(name=name, age='castle' if idx == 0 else 'imperial', cost=cost, research_time_s=t.get('ResearchTime'),
                effect=line[0][len(name):].strip(' ()') if line else None, raw=line[0] if line else None)

def uts(civname):
    ls = HELP[civname]; i = [j for j, l in enumerate(ls) if l.startswith('Unique Tech')][0]
    out = []
    for l in ls[i + 1:]:
        if l.startswith('Team Bonus'): break
        out.append(l.split(' (')[0].strip())
    return out

START0 = dict(food=0, wood=0, gold=0, stone=0, extra_villagers=0, extra_scouts=0, notes='')
OUT = collections.OrderedDict()
SRC = ['https://github.com/SiegeEngineers/aoe2techtree/blob/master/data/data.json (+ data/locales/en/strings.json): in-game civ help strings, local copy D:\\aoe2_build_order\\data\\data.json + locales_en.json',
       'https://aoe2techtree.net/']
for name in d['civs']:
    s = S.get(name, {})
    e = collections.OrderedDict()
    st = dict(START0); sr = []
    if 'start' in s:
        x = dict(s['start']); k = x.pop('key'); st.update(x); sr.append(R(name, k))
    st['raw'] = sr; e['start'] = st
    e['gather'] = [dict(target=tgt, multiplier=m, from_age=fa, notes=n, raw=R(name, k)) for k, tgt, m, fa, n in s.get('gather', [])]
    v = dict(cost_multiplier=1.0, train_time_multiplier=1.0, carry_capacity=0, walk_speed_multiplier=1.0, notes='', raw=[])
    if 'vil' in s:
        x = dict(s['vil']); k = x.pop('key'); v.update(x); v['raw'] = [R(name, k)]
    e['villager'] = v
    e['building_cost'] = [dict(building=b, resource=r, multiplier=m, flat_delta=('see raw' if m is None else None), from_age=fa, raw=R(name, k)) for k, b, r, m, fa in s.get('bc', [])]
    a = dict(cost_multiplier_by_resource={'food': 1, 'gold': 1}, time_multiplier=1, notes='', raw=[])
    if 'age_up' in s:
        x = dict(s['age_up']); k = x.pop('key'); a.update(x); a['raw'] = [R(name, k)]
    e['age_up'] = a
    e['unit_cost'] = [dict(unit_or_line=u, multiplier=m, resource=r, from_age=fa, raw=R(name, k)) for k, u, m, r, fa in s.get('uc', [])]
    e['production_speed'] = [dict(building=b, multiplier=m, from_age=fa, raw=R(name, k)) for k, b, m, fa in s.get('ps', [])]
    e['free_or_auto_techs'] = [dict(tech=t, effect=ef, age=ag, raw=R(name, k)) for k, t, ef, ag in s.get('free', [])]
    e['unique_techs'] = [ut_entry(name, n, i) for i, n in enumerate(uts(name)) if any(n.startswith(q) for q in s.get('ut', []))]
    e['other_econ'] = [dict(raw=R(name, k)) for k in s.get('oe', [])]
    ti = [j for j, l in enumerate(HELP[name]) if l.startswith('Team Bonus')][0]
    tl = HELP[name][ti + 1:]
    tb = []
    for k in s.get('team', []):
        m = [l for l in tl if k in l]
        assert m, (name, k)
        tb.append(dict(raw=m[0]))
    e['team_bonus_econ'] = tb
    e['sources'] = SRC
    e['all_bonus_lines_raw'] = HELP[name]
    OUT[name] = e
json.dump(OUT, open(D + r'\build_orders\civ_bonuses.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
print(len(OUT), 'civs')
for n, e in OUT.items():
    if e['unique_techs']: print(n, [(u['name'], u['age'], u['cost']) for u in e['unique_techs']])
