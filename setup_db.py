"""Crée une petite base SQLite fictive (substitut de SQL Server pour s'exercer)."""
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)
conn = sqlite3.connect("pts_demo.db")
conn.executescript("""
DROP TABLE IF EXISTS trades;
DROP TABLE IF EXISTS clients;
CREATE TABLE clients (
    client_id INTEGER PRIMARY KEY, name TEXT, country TEXT);
CREATE TABLE trades (
    trade_id INTEGER PRIMARY KEY, trade_date TEXT,
    client_id INTEGER REFERENCES clients(client_id),
    instrument TEXT, asset_class TEXT, side TEXT,
    quantity INTEGER, price REAL);
""")
clients = [(1, "Client A", "CH"), (2, "Client B", "LU"), (3, "Client C", "SG"),
           (4, "Client D", "CA"), (5, "Client E", "CH")]
instruments = [("NESN.SW", "Equity"), ("NOVN.SW", "Equity"), ("EURUSD", "FX"),
               ("USDCHF", "FX"), ("US10Y", "Bond"), ("SPX_FUT", "Future")]
conn.executemany("INSERT INTO clients VALUES (?,?,?)", clients)

today = date(2026, 12, 7)
rows = []
for i in range(1, 201):
    instr, cls = random.choice(instruments)
    rows.append((i, str(today - timedelta(days=random.randint(0, 60))),
                 random.choice(clients)[0], instr, cls,
                 random.choice(["BUY", "SELL"]),
                 random.randint(1, 50) * 100, round(random.uniform(50, 500), 2)))
conn.executemany("INSERT INTO trades VALUES (?,?,?,?,?,?,?,?)", rows)
conn.commit()
print("Base créée : 5 clients, 200 trades (données fictives).")
