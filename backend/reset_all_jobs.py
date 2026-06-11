import sqlite3

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=30)

# Reset stuck running jobs back to pending
r1 = con.execute("UPDATE jobs SET status='pending', error=NULL WHERE status='running'").rowcount

# Reset failed lock-error jobs for channels that are still pending
r2 = con.execute("""
    UPDATE jobs SET status='pending', error=NULL, retry_count=0
    WHERE status='failed' AND type='analyze_channel'
    AND (error LIKE '%database is locked%' OR error LIKE '%reset: server restarted%')
""").rowcount

con.commit()

p = con.execute("SELECT COUNT(*) FROM jobs WHERE status='pending'").fetchone()[0]
print(f"Reset running: {r1}, Reset lock-failed: {r2}, Total pending now: {p}")

for row in con.execute("SELECT id, payload FROM jobs WHERE status='pending'"):
    import json
    try:
        url = json.loads(row[1]).get("url", "")[-45:]
    except Exception:
        url = str(row[1])[:45]
    print(f"  {row[0][:8]} {url}")

con.close()
