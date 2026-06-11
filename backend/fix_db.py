"""
Emergency DB cleanup + WAL mode fix.
Run while backend is STOPPED.
"""
import sqlite3, json

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=30)

# 1. Enable WAL mode directly
mode = con.execute("PRAGMA journal_mode = WAL").fetchone()[0]
print(f"WAL mode set: {mode}")

# 2. Set busy timeout at DB level
con.execute("PRAGMA busy_timeout = 30000")
print("Busy timeout set: 30000ms")

# 3. Find all pending jobs, keep only one per channel (the latest)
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
    url = payload.get("url", "")
    ch_id = payload.get("channel_id", jid)

    # Cancel junk test URLs
    if any(x in url for x in ["stress_test", "concurrent_test", "recovery_test"]):
        cancel.append((jid, "test URL"))
        continue

    # Keep latest per channel_id, cancel older duplicates
    if ch_id in seen:
        cancel.append((jid, "duplicate"))
    else:
        seen.add(ch_id)
        keep.append((jid, url))

print(f"\nKeeping {len(keep)} jobs:")
for jid, url in keep:
    print(f"  {jid[:8]} {url[-40:]}")

print(f"\nCancelling {len(cancel)} jobs:")
for jid, reason in cancel:
    print(f"  {jid[:8]} ({reason})")
    con.execute(
        "UPDATE jobs SET status='failed', error=? WHERE id=?",
        (f"cancelled: {reason}", jid)
    )

# 4. Reset all "pending" channels back to pending (not analyzing)
# so they don't get stuck in mid-transition states
con.execute("UPDATE channels SET status='pending' WHERE status='analyzing'")
rows_reset = con.execute("SELECT changes()").fetchone()[0]
print(f"\nReset {rows_reset} 'analyzing' channels back to 'pending'")

con.commit()
con.close()

print("\nDB cleanup complete. Now restart the backend.")
print("Jobs remaining:", len(keep))
