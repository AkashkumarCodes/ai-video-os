import sqlite3

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=30)  # wait up to 30s for lock

# Find all pending jobs, group by channel_id, keep latest per channel
rows = con.execute("""
    SELECT id, payload, created_at
    FROM jobs WHERE status = 'pending'
    ORDER BY created_at DESC
""").fetchall()

import json
seen_channels = set()
to_cancel = []
for jid, payload_str, created_at in rows:
    try:
        payload = json.loads(payload_str) if payload_str else {}
    except Exception:
        payload = {}
    ch_id = payload.get("channel_id", "")
    url = payload.get("url", "")

    # Cancel test/stress URLs
    if any(x in url for x in ["stress_test", "concurrent_test", "recovery_test"]):
        to_cancel.append(jid)
        continue

    # Keep first (latest) per channel, cancel rest
    if ch_id in seen_channels:
        to_cancel.append(jid)
    else:
        seen_channels.add(ch_id)

print(f"Cancelling {len(to_cancel)} duplicate/test pending jobs")
for jid in to_cancel:
    con.execute(
        "UPDATE jobs SET status='failed', error='cancelled: superseded or test URL' WHERE id=?",
        (jid,)
    )

con.commit()

remaining = con.execute("SELECT COUNT(*) FROM jobs WHERE status='pending'").fetchone()[0]
print(f"Remaining pending jobs: {remaining}")
for r in con.execute("SELECT id, payload FROM jobs WHERE status='pending' ORDER BY created_at"):
    try:
        url = json.loads(r[1]).get("url", "")[-40:]
    except Exception:
        url = str(r[1])[:40]
    print(f"  {r[0][:8]} {url}")

con.close()
