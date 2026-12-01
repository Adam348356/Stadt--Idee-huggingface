"""Simple account registration, login and profile storage for the city-idea app."""
import hashlib, hmac, os, sqlite3
from project_store import PROJECTS_DB
AUTH_DB=PROJECTS_DB.parent/"accounts.sqlite3"
ITERATIONS=310_000
def _connect():
 c=sqlite3.connect(AUTH_DB,timeout=15)
 c.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, salt BLOB NOT NULL, password_hash BLOB NOT NULL, city TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
 cols={r[1] for r in c.execute("PRAGMA table_info(users)")}
 if "profile_photo" not in cols: c.execute("ALTER TABLE users ADD COLUMN profile_photo BLOB")
 c.commit(); return c
def _hash(password,salt): return hashlib.pbkdf2_hmac("sha256",password.encode(),salt,ITERATIONS)
def register(username,password,city):
 username=username.strip().lower(); city=city.strip()
 if len(username)<3 or len(username)>40: raise ValueError("Der Benutzername muss zwischen 3 und 40 Zeichen lang sein.")
 if not username.replace("_","").replace("-","").isalnum(): raise ValueError("Bitte einen gültigen Benutzernamen verwenden (Buchstaben, Zahlen, - oder _).")
 if len(password)<10: raise ValueError("Das Passwort muss mindestens 10 Zeichen lang sein.")
 if not city or len(city)>100: raise ValueError("Bitte gib deine Stadt an.")
 salt=os.urandom(16); digest=_hash(password,salt); c=_connect()
 try: c.execute("INSERT INTO users(username,salt,password_hash,city) VALUES(?,?,?,?)",(username,salt,digest,city)); c.commit()
 except sqlite3.IntegrityError: raise ValueError("Dieser Benutzername ist bereits vergeben.")
 finally: c.close()
 return username,city
def login(username,password):
 c=_connect()
 try: row=c.execute("SELECT salt,password_hash,city FROM users WHERE username=?",(username.strip().lower(),)).fetchone()
 finally: c.close()
 if not row or not hmac.compare_digest(_hash(password,row[0]),row[1]): return None
 return username.strip().lower(),row[2]
def get_profile_photo(username):
 c=_connect()
 try: row=c.execute("SELECT profile_photo FROM users WHERE username=?",(username.strip().lower(),)).fetchone()
 finally: c.close()
 return row[0] if row else None
def save_profile_photo(username,photo_bytes):
 c=_connect()
 try: c.execute("UPDATE users SET profile_photo=? WHERE username=?",(photo_bytes,username.strip().lower())); c.commit()
 finally: c.close()
