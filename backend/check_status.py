import sqlite3, json, time

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=10)

print("=== CHANNELS ===")
for r in con.execute("SELECT name, status, url FROM channels ORDER BY created_at"):
    name = (r[0] or r[2].split("@")[-1])[:20]
    print(f"  {r[1]:12s} {name}")

print()
print("=== JOBS ===")
for r in con.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status"):
    print(f"  {r[0]:12s} {r[1]}")

print()
print("=== FAILED JOB ERRORS ===")
for r in con.execute("SELECT payload, error FROM jobs WHERE status='failed' ORDER BY created_at DESC LIMIT 10"):
    try:
        url = json.loads(r[0]).get("url", "")[-35:] if r[0] else ""
    except Exception:
        url = ""
    err = (r[1] or "")[:100]
    print(f"  {url}")
    print(f"    {err}")

print()
vids = con.execute("SELECT COUNT(*) FROM channel_videos").fetchone()[0]
print(f"Total videos stored: {vids}")

con.close()
