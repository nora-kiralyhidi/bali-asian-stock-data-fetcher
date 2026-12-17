# Migration: rename Hungarian sector names to English in the reports table.
# Run once on the server after pulling the renamed code. Safe to run again.
import sqlite3

DB_NAME = "bali_data.db"

SECTOR_MAP = {
    "Félvezetők": "Semiconductors",
    "Autóipar": "Automotive",
    "Telekom": "Telecom",
    "Energia": "Energy",
    "Pénzügy": "Finance",
    "Pénzügy / Fintech": "Finance / Fintech",
    "Fogyasztási cikkek": "Consumer goods",
    "Bányászat": "Mining",
    "Megújuló energia": "Renewable energy",
    "Egészségügy": "Healthcare",
    "Technológia": "Technology",
    "E-kereskedelem": "E-commerce",
    "Digitális média": "Digital media",
    "Utazás": "Travel",
    "Logisztika": "Logistics",
    "Ingatlan": "Real estate",
}

conn = sqlite3.connect(DB_NAME)
c = conn.cursor()

total = 0
for old, new in SECTOR_MAP.items():
    c.execute("UPDATE reports SET sector = ? WHERE sector = ?", (new, old))
    print(f"{old} -> {new}: {c.rowcount} rows")
    total += c.rowcount

conn.commit()
print("Total rows updated:", total)

print("Sectors in the database now:")
for row in c.execute("SELECT sector, COUNT(*) FROM reports GROUP BY sector ORDER BY sector"):
    print(row)

conn.close()