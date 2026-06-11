import sqlite3, json

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=30)

rows = con.execute(
    "SELECT id, payload, created_at FROM jobs WHERE status='pending' ORDER BY created_at DESC"
).fetchall()

seen = set()
cancel = []
keep = []
for jid, payload_str, ts in rows:
    try:
        payload = json.loads(payload_str or "{}")
    except Exception:
        payload = {}
    ch_id = payload.get("channel_id", jid)
    url = payload.get("url", "")
    if ch_id in seen:
        cancel.append(jid)
    else:
        seen.add(ch_id)
        keep.append((jid, url))

for jid in cancel:
    con.execute("UPDATE jobs SET status='failed', error='cancelled: duplicate' WHERE id=?", (jid,))

con.commit()
print(f"Kept {len(keep)}, cancelled {len(cancel)} duplicates")
for jid, url in keep:
    print(f"  {jid[:8]} {url[-45:]}")
con.close()
