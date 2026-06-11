import sqlite3

db = r"C:\Users\Akash Kumar\ai-video-os\data\database\ai_video_os.db"
con = sqlite3.connect(db, timeout=30)

# Cancel all pending and running jobs
r = con.execute(
    "UPDATE jobs SET status='failed', error='cancelled by user' WHERE status IN ('pending','running')"
).rowcount
con.commit()
print(f"Cancelled {r} jobs")

# Show final state
print("\n=== JOBS ===")
for row in con.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status"):
    print(f"  {row[0]:12s} {row[1]}")

print("\n=== CHANNELS ===")
for row in con.execute("SELECT name, status FROM channels ORDER BY created_at"):
    print(f"  {(row[0] or '')[:25]:25s} {row[1]}")

con.close()
