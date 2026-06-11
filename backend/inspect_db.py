import sqlite3, json, sys
sys.stdout.reconfigure(encoding="utf-8")

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db)

print("=== TABLES ===")
for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
    count = con.execute(f"SELECT COUNT(*) FROM {r[0]}").fetchone()[0]
    print(f"  {r[0]:35s} {count} rows")

print("\n=== SAMPLE CHANNEL ===")
row = con.execute("SELECT * FROM channels LIMIT 1").fetchone()
cols = [d[0] for d in con.execute("PRAGMA table_info(channels)")]
for c, v in zip([c[1] for c in con.execute("PRAGMA table_info(channels)")], row):
    print(f"  {c:25s} {str(v)[:100] if v else 'NULL'}")

print("\n=== SAMPLE CHANNEL_VIDEO ===")
row = con.execute("SELECT * FROM channel_videos LIMIT 1").fetchone()
if row:
    for c in con.execute("PRAGMA table_info(channel_videos)"):
        val = row[c[0]]
        print(f"  {c[1]:25s} {str(val)[:100] if val else 'NULL'}")

print("\n=== CHANNEL_VIDEOS COLUMNS ===")
for c in con.execute("PRAGMA table_info(channel_videos)"):
    print(f"  {c[0]} {c[1]:25s} {c[2]}")

con.close()
