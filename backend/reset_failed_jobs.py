import sqlite3

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=30)

reset = con.execute("""
    UPDATE jobs SET status='pending', error=NULL, retry_count=0
    WHERE status IN ('failed','running')
    AND type='analyze_channel'
    AND id IN (
        SELECT j.id FROM jobs j
        WHERE json_extract(j.payload, '$.channel_id') IN (
            SELECT id FROM channels WHERE status='pending'
        )
    )
""").rowcount
con.commit()

pending_count = con.execute("SELECT COUNT(*) FROM jobs WHERE status='pending'").fetchone()[0]
print(f"Reset {reset} jobs back to pending")
print(f"Total pending jobs now: {pending_count}")
for r in con.execute("SELECT id, payload FROM jobs WHERE status='pending'"):
    import json
    try:
        url = json.loads(r[1]).get("url", "")[-45:]
    except Exception:
        url = str(r[1])[:45]
    print(f"  {r[0][:8]} {url}")
con.close()
