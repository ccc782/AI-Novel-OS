import requests, json

BASE = 'http://localhost:8001'

print("=== PHASE 3 TEST: Proposal Card Drawing System ===\n")

# Test 1: Generate proposal → verify card data included
print("=== TEST 1: Proposal includes card data ===")
r = requests.post(f'{BASE}/generate_proposal', json={
    'seed': '修仙世界，凡人逆天改命'
})
d = r.json()
assert r.status_code == 200, f"Status: {r.status_code}"
assert 'world_card' in d, "Missing world_card"
assert 'character_card' in d, "Missing character_card"
assert 'golden_finger_card' in d, "Missing golden_finger_card"
print(f'Title: {d["title"]}  |  Genre: {d["genre"]}')
print(f'World Card: {d["world_card"]["name"]} [{d["world_card"]["rarity_name"]}]')
print(f'Character Card: {d["character_card"]["name"]} [{d["character_card"]["rarity_name"]}]')
print(f'Golden Finger Card: {d["golden_finger_card"]["name"]} [{d["golden_finger_card"]["rarity_name"]}]')
print('✅ All card fields present')

# Test 2: Reshuffle world card
print("\n=== TEST 2: Reshuffle World Card ===")
r2 = requests.post(f'{BASE}/proposal_reshuffle', json={
    'seed': '修仙世界，凡人逆天改命',
    'section': 'world',
    'genre': '修仙'
})
d2 = r2.json()
assert r2.status_code == 200, f"Status: {r2.status_code}"
assert 'card' in d2, "Missing reshuffled card"
assert 'world_setting' in d2, "Missing world_setting"
print(f'New World Card: {d2["card"]["name"]} [{d2["card"]["rarity_name"]}]')
print(f'World setting: {d2["world_setting"][:60]}...')
print('✅ World card reshuffled')

# Test 3: Reshuffle character card
print("\n=== TEST 3: Reshuffle Character Card ===")
r3 = requests.post(f'{BASE}/proposal_reshuffle', json={
    'seed': '修仙世界，凡人逆天改命',
    'section': 'character',
    'genre': '修仙'
})
d3 = r3.json()
assert r3.status_code == 200
assert 'protagonist' in d3, "Missing protagonist"
print(f'New Character Card: {d3["card"]["name"]} [{d3["card"]["rarity_name"]}]')
print(f'Protagonist: {d3["protagonist"]["name"]} - {d3["protagonist"]["personality"]}')
print('✅ Character card reshuffled')

# Test 4: Reshuffle golden finger card
print("\n=== TEST 4: Reshuffle Golden Finger Card ===")
r4 = requests.post(f'{BASE}/proposal_reshuffle', json={
    'seed': '修仙世界，凡人逆天改命',
    'section': 'golden_finger',
    'genre': '修仙'
})
d4 = r4.json()
assert r4.status_code == 200
assert 'golden_finger' in d4, "Missing golden_finger"
print(f'New Golden Finger Card: {d4["card"]["name"]} [{d4["card"]["rarity_name"]}]')
print(f'Golden Finger: {d4["golden_finger"][:60]}...')
print('✅ Golden finger card reshuffled')

# Test 5: Multiple reshuffles produce different cards
print("\n=== TEST 5: Reshuffle produces different results ===")
cards_seen = set()
for i in range(5):
    r5 = requests.post(f'{BASE}/proposal_reshuffle', json={
        'seed': f'修仙世界_{i}',
        'section': 'world',
        'genre': '修仙'
    })
    d5 = r5.json()
    cards_seen.add(d5['card']['name'])
print(f'Unique world cards drawn across 5 attempts: {len(cards_seen)}')
assert len(cards_seen) > 1, "All reshuffles returned the same card"
print('✅ Reshuffle produces variety')

# Test 6: Empty seed (random) still generates proposal with cards
print("\n=== TEST 6: Empty seed generates proposal with cards ===")
r6 = requests.post(f'{BASE}/generate_proposal', json={'seed': ''})
d6 = r6.json()
assert r6.status_code == 200
assert d6['world_card'] is not None, "No world card with empty seed"
print(f'Empty seed → {d6["genre"]} | {d6["world_card"]["name"]} | {d6["character_card"]["name"]}')
print('✅ Empty seed works')

# Test 7: Proposal from cards → create project
print("\n=== TEST 7: Card-based Proposal → Create Book ===")
r7 = requests.post(f'{BASE}/generate_proposal', json={
    'seed': '都市重生，商战逆袭'
})
d7 = r7.json()
assert r7.status_code == 200
assert d7['genre'] == '都市', f"Expected 都市, got {d7['genre']}"
r7b = requests.post(f'{BASE}/start_project', json={
    'title': d7['title'],
    'seed': '都市重生，商战逆袭',
    'total_chapters': 10,
})
d7b = r7b.json()
assert r7b.status_code == 200
print(f'Project: {d7b["title"]} | Volumes: {len(d7b["volume_outlines"])} | Chaps: {len(d7b["chapter_outlines"])}')
print('✅ Card-based proposal → project created successfully')

print('\n========================================')
print('=== ALL PHASE 3 TESTS PASSED ===')
print('========================================')