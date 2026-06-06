import json, urllib.request

BASE = "http://localhost:8001"

def api(path, method="GET", body=None):
    url = f"{BASE}{path}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())

print("[POST /start_project]")
r = api("/start_project", "POST", {
    "title": "星际迷航",
    "seed": "一个科幻探索者的星际冒险故事，人类在AI帮助下探索宇宙未知奥秘",
    "total_chapters": 5
})
pid = r["project_id"]
print(f"  项目ID: {pid}  |  题材: {r['genre']}  |  总章节: {r['total_chapters']}")
print(f"  角色: {[c['name'] + '(' + c['role'] + ')' for c in r['characters']]}")
print(f"  世界观: {r['world']['rules']}")
print()

print("[POST /generate_next_chapter] x5")
for i in range(5):
    ch = api(f"/generate_next_chapter?project_id={pid}", "POST")
    plan = ch["chapter_plan"]
    audit = ch["audit"]
    content_preview = ch["content"].replace("\n", " ")[:60]
    print(f"  Ch.{ch['chapter_index']} | {ch['title'][:20]} | {ch['word_count']}w | audit={audit['status']} | {content_preview}...")
print()

print("[GET /get_state]")
s = api(f"/get_state?project_id={pid}")
print(f"  进度: {s['current_chapter']}/{s['total_chapters_planned']}")
print(f"  角色状态:")
for c in s["characters"]:
    print(f"    {c['name']}({c['role']}): {c['current_state']}  history={c['state_history']}")
print(f"  时间线: {[(t['chapter'], t['events'][0]) for t in s['timeline']]}")
print(f"  Diff Log: {len(s['diff_log'])}条, 全部merged={all(d['status']=='merged' for d in s['diff_log'])}")
print()
print("Done! 系统升级后运行正常。")