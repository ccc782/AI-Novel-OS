"""E2E test for Card System (抽卡系统)"""
import requests

print("=== TEST 1: Draw World Cards ===")
r = requests.post('http://localhost:8001/draw_world_cards?genre=修仙&count=3')
d = r.json()
print(f'Status: {r.status_code}')
cards = d['cards']
print(f'Draw {len(cards)} world cards:')
for c in cards:
    print(f'  [{c["rarity_name"]}] {c["name"]} — {c["description"][:40]}...')
    print(f'    Rules: {c["world_rules"]}')
    print(f'    Locations: {list(c["locations"].keys())}')
assert len(cards) == 3

print('\n=== TEST 2: Draw Character Cards ===')
r = requests.post('http://localhost:8001/draw_character_cards?genre=修仙&count=5')
d = r.json()
print(f'Status: {r.status_code}')
cards = d['cards']
print(f'Draw {len(cards)} character cards:')
for c in cards:
    print(f'  [{c["rarity_name"]}] {c["name"]} [{c["role"]}] — {c["personality"]}')
assert len(cards) == 5

print('\n=== TEST 3: Draw Golden Finger Cards ===')
r = requests.post('http://localhost:8001/draw_golden_finger_cards?genre=修仙&count=3')
d = r.json()
print(f'Status: {r.status_code}')
cards = d['cards']
print(f'Draw {len(cards)} golden finger cards:')
for c in cards:
    print(f'  [{c["rarity_name"]}] {c["name"]} [{c["finger_type"]}] — {c["description"][:40]}...')
    print(f'    Effects: {c["effects"]}')
assert len(cards) == 3

print('\n=== TEST 4: Draw All Cards ===')
r = requests.post('http://localhost:8001/draw_cards?genre=修仙&world_count=3&char_count=5&finger_count=3')
d = r.json()
print(f'Status: {r.status_code}')
print(f'World cards: {len(d["world_cards"])}')
print(f'Character cards: {len(d["character_cards"])}')
print(f'Golden finger cards: {len(d["golden_finger_cards"])}')
assert len(d['world_cards']) == 3
assert len(d['character_cards']) == 5
assert len(d['golden_finger_cards']) == 3

# Check rarity distribution
all_cards = d['world_cards'] + d['character_cards'] + d['golden_finger_cards']
rarity_counts = {}
for c in all_cards:
    r = c['rarity']
    rarity_counts[r] = rarity_counts.get(r, 0) + 1
print(f'Rarity distribution: {rarity_counts}')

print('\n=== TEST 5: Different Genre Card Draw ===')
r = requests.post('http://localhost:8001/draw_cards?genre=都市&world_count=2&char_count=3&finger_count=2')
d = r.json()
print(f'Status: {r.status_code}')
print(f'Urban world cards: {len(d["world_cards"])}')
print(f'Urban character cards: {len(d["character_cards"])}')
print(f'Urban golden finger cards: {len(d["golden_finger_cards"])}')
for c in d['world_cards']:
    print(f'  [{c["rarity_name"]}] {c["name"]}')
assert len(d['world_cards']) == 2
assert len(d['character_cards']) == 3
assert len(d['golden_finger_cards']) == 2

print('\n=== ALL CARD TESTS PASSED ===')