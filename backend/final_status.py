import sqlite3
import sys
sys.stdout.reconfigure(encoding="utf-8")

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=10)

print("=== FINAL STATUS ===")
for r in con.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status"):
    print(f"  jobs {r[0]}: {r[1]}")

analyzed = con.execute("SELECT COUNT(*) FROM channels WHERE status='analyzed'").fetchone()[0]
pending  = con.execute("SELECT COUNT(*) FROM channels WHERE status='pending'").fetchone()[0]
vids     = con.execute("SELECT COUNT(*) FROM channel_videos").fetchone()[0]

print(f"  channels analyzed: {analyzed}")
print(f"  channels pending:  {pending}")
print(f"  total videos stored: {vids}")

print("\n=== CHANNELS ===")
for r in con.execute("SELECT name, status FROM channels ORDER BY created_at"):
    print(f"  {(r[0] or '')[:30]:30s} {r[1]}")

con.close()
