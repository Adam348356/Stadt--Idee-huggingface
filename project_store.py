"""Local, persistent storage for submitted city improvement proposals."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import numpy as np
from PIL import Image


PROJECTS_DB = Path(__file__).resolve().parent / "submitted_projects.sqlite3"

_OBJECT_WORDS = {
    "Bäume": ("Baum", "Bäume"),
    "Beete": ("Beet", "Beete"),
    "Fahrradständer": ("Fahrradständer", "Fahrradständer"),
    "Bänke": ("Bank", "Bänke"),
}


def _connect(database: Path) -> sqlite3.Connection:
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL DEFAULT '',
            city TEXT NOT NULL DEFAULT '',
            author TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            counts_json TEXT NOT NULL,
            items_json TEXT NOT NULL,
            original_png BLOB NOT NULL,
            edited_png BLOB NOT NULL,
            annotated_png BLOB NOT NULL
        )
        """
    )
    project_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(projects)").fetchall()
    }
    if "location" not in project_columns:
        connection.execute("ALTER TABLE projects ADD COLUMN location TEXT NOT NULL DEFAULT ''")
    if "city" not in project_columns:
        connection.execute("ALTER TABLE projects ADD COLUMN city TEXT NOT NULL DEFAULT ''")
    if "author" not in project_columns:
        connection.execute("ALTER TABLE projects ADD COLUMN author TEXT NOT NULL DEFAULT ''")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS project_comments (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               project_id TEXT NOT NULL,
               author TEXT NOT NULL,
               body TEXT NOT NULL,
               created_at TEXT NOT NULL,
               FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
           )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS project_likes (
               project_id TEXT NOT NULL,
               voter_id TEXT NOT NULL,
               created_at TEXT NOT NULL,
               PRIMARY KEY(project_id, voter_id),
               FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
           )"""
    )
    # Older deployed databases may have been created before the composite
    # primary key was introduced. Remove duplicate rows and enforce uniqueness
    # explicitly so one browser identity can only like a project once.
    connection.execute(
        """DELETE FROM project_likes
           WHERE rowid NOT IN (
               SELECT MIN(rowid)
               FROM project_likes
               GROUP BY project_id, voter_id
           )"""
    )
    connection.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS idx_project_likes_project_voter
           ON project_likes(project_id, voter_id)"""
    )
    connection.commit()
    return connection


def _image_png(image: Image.Image | np.ndarray) -> bytes:
    if isinstance(image, np.ndarray):
        image = Image.fromarray(np.asarray(image, dtype=np.uint8))
    buffer = BytesIO()
    image.convert("RGB").save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def describe_project(counts: dict[str, int]) -> tuple[str, str]:
    """Create an editable German title and summary from the classified objects."""
    active = [(name, int(count)) for name, count in counts.items() if int(count) > 0]
    if not active:
        raise ValueError("Für einen Projektvorschlag muss mindestens ein Objekt erkannt sein.")

    phrases = []
    for name, count in active:
        singular, plural = _OBJECT_WORDS.get(name, (name, name))
        phrases.append(f"{count} {singular if count == 1 else plural}")

    if len(phrases) == 1:
        objects_text = phrases[0]
    elif len(phrases) == 2:
        objects_text = " und ".join(phrases)
    else:
        objects_text = ", ".join(phrases[:-1]) + " und " + phrases[-1]

    categories = {name for name, _ in active}
    has_greenery = bool(categories & {"Bäume", "Beete"})
    has_bikes = "Fahrradständer" in categories
    has_benches = "Bänke" in categories
    if has_greenery and has_bikes:
        theme = "Grüner und fahrradfreundlicher Platz"
    elif has_greenery:
        theme = "Mehr Grün am Platz"
    elif has_bikes and has_benches:
        theme = "Gut ankommen und verweilen"
    elif has_bikes:
        theme = "Besser mit dem Rad unterwegs"
    elif has_benches:
        theme = "Ein Platz zum Verweilen"
    else:
        theme = "Eine Idee für den Stadtplatz"

    total = sum(count for _, count in active)
    title = f"{theme}: {objects_text}"
    description_parts = [f"Der Entwurf ergänzt den öffentlichen Ort um {objects_text}."]
    benefits = []
    if "Bäume" in categories:
        benefits.append("Bäume spenden Schatten und bringen mehr Grün.")
    if "Beete" in categories:
        benefits.append("Beete bringen Blüten und Farbe.")
    if has_bikes:
        benefits.append("Fahrradständer schaffen geordnete Abstellplätze.")
    if has_benches:
        benefits.append("Bänke bieten Sitzplätze zum Ausruhen.")
    description_parts.extend(benefits)
    description_parts.append(
        f"Insgesamt umfasst der Vorschlag {total} "
        f'{"Ergänzung" if total == 1 else "Ergänzungen"}.'
    )
    return title, " ".join(description_parts)


def _normalize_city(value: str) -> str:
    return " ".join(str(value or "").casefold().replace("ß", "ss").split())


def validate_project_city(location: str, account_city: str) -> None:
    """Reject project locations that cannot be verified inside the user's registered city."""
    clean_location = str(location or "").strip()
    clean_city = str(account_city or "").strip()
    if not clean_location or not clean_city:
        raise ValueError("Bitte gib einen Ort und deine registrierte Stadt an.")
    try:
        from geopy.geocoders import Nominatim
        result = Nominatim(user_agent="meine_stadt_meine_idee").geocode(
            clean_location, addressdetails=True, exactly_one=True, timeout=10
        )
    except Exception as exc:
        raise ValueError("Der Ort konnte gerade nicht überprüft werden. Bitte versuche es erneut.") from exc
    if not result:
        raise ValueError("Der angegebene Ort wurde nicht gefunden. Bitte prüfe die Adresse.")
    address = (result.raw or {}).get("address", {})
    city_values = [
        address.get(key) for key in ("city", "town", "village", "municipality", "borough")
        if address.get(key)
    ]
    resolved_cities = {_normalize_city(value) for value in city_values}
    expected = _normalize_city(clean_city)
    if expected not in resolved_cities:
        actual = city_values[0] if city_values else ""
        if actual:
            raise ValueError(f"Dieses Projekt liegt in {actual}, dein Konto ist aber auf {clean_city} eingestellt. Du kannst nur Projekte aus deiner eigenen Stadt einreichen.")
        raise ValueError("Die Stadt des angegebenen Ortes konnte nicht eindeutig überprüft werden. Bitte gib eine genauere Adresse mit Stadt an.")


def save_project(
    title: str,
    description: str,
    counts: dict[str, int],
    items: list[dict],
    original: Image.Image,
    edited: np.ndarray,
    annotated: np.ndarray,
    database: Path = PROJECTS_DB,
    location: str = "",
    city: str = "",
    author: str = "",
) -> str:
    clean_title = title.strip()
    clean_description = description.strip()
    clean_location = location.strip()[:120]
    clean_city = city.strip()[:100]
    if not clean_title or not clean_description:
        raise ValueError("Titel und Beschreibung dürfen nicht leer sein.")
    validate_project_city(clean_location, clean_city)

    project_id = uuid4().hex
    serializable_items = [
        {
            key: item[key]
            for key in ("number", "label", "confidence", "position", "size")
        }
        for item in items
    ]
    connection = _connect(database)
    try:
        connection.execute(
            """INSERT INTO projects
               (id, title, description, location, city, author, created_at, counts_json, items_json,
                original_png, edited_png, annotated_png)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                project_id,
                clean_title,
                clean_description,
                clean_location,
                clean_city,
                author.strip()[:40],
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                json.dumps(counts, ensure_ascii=False),
                json.dumps(serializable_items, ensure_ascii=False),
                _image_png(original),
                _image_png(edited),
                _image_png(annotated),
            ),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return project_id


def load_projects(database: Path = PROJECTS_DB, voter_id: str | None = None, city: str | None = None) -> list[dict]:
    if not database.exists():
        return []
    connection = _connect(database)
    try:
        rows = connection.execute(
            """SELECT id, title, description, location, city, author, created_at, counts_json, items_json,
                      original_png, edited_png, annotated_png,
                      (SELECT COUNT(*) FROM project_likes l WHERE l.project_id = p.id) AS like_count,
                      (SELECT COUNT(*) FROM project_comments c WHERE c.project_id = p.id) AS comment_count,
                      EXISTS(SELECT 1 FROM project_likes l
                             WHERE l.project_id = p.id AND l.voter_id = ?) AS liked_by_viewer
               FROM projects p ORDER BY like_count DESC, created_at DESC, rowid DESC""",
            (voter_id or "",),
        ).fetchall()
    finally:
        connection.close()

    if city:
        rows = [row for row in rows if str(row["city"] or "").strip().casefold() == city.strip().casefold()]

    return [
        {
            "id": row["id"],
            "city": row["city"],
            "author": row["author"],
            "title": row["title"],
            "description": row["description"],
            "location": row["location"],
            "created_at": row["created_at"],
            "counts": json.loads(row["counts_json"]),
            "items": json.loads(row["items_json"]),
            "original_png": row["original_png"],
            "edited_png": row["edited_png"],
            "annotated_png": row["annotated_png"],
            "like_count": row["like_count"],
            "comment_count": row["comment_count"],
            "liked_by_viewer": bool(row["liked_by_viewer"]),
        }
        for row in rows
    ]


def load_featured_project_image(database: Path = PROJECTS_DB) -> bytes | None:
    """Return one recent project preview for the shared app header."""
    if not database.exists():
        return None
    connection = _connect(database)
    try:
        row = connection.execute(
            """SELECT edited_png FROM projects
               ORDER BY created_at DESC, rowid DESC
               LIMIT 1"""
        ).fetchone()
        return row["edited_png"] if row else None
    finally:
        connection.close()


def load_project(project_id: str, database: Path = PROJECTS_DB) -> dict | None:
    if not database.exists():
        return None
    for project in load_projects(database):
        if project["id"] == project_id:
            return project
    return None


def toggle_like(project_id: str, voter_id: str, database: Path = PROJECTS_DB, city: str = "") -> bool:
    """Toggle one like per persistent browser identity; return the new state."""
    if not voter_id.strip():
        raise ValueError("Für ein Like fehlt die Besucherkennung.")
    connection = _connect(database)
    try:
        # Serialize the read/modify/write sequence. The unique index above is
        # the final guard against duplicate likes from concurrent requests.
        connection.execute("BEGIN IMMEDIATE")
        exists = connection.execute(
            "SELECT 1 FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if exists is None:
            raise ValueError("Dieses Projekt wurde nicht gefunden.")
        project_city = connection.execute("SELECT city FROM projects WHERE id = ?", (project_id,)).fetchone()["city"]
        if not city.strip() or _normalize_city(project_city) != _normalize_city(city):
            raise ValueError("Du kannst nur Projekte aus deiner eigenen Stadt liken.")
        liked = connection.execute(
            "SELECT 1 FROM project_likes WHERE project_id = ? AND voter_id = ?",
            (project_id, voter_id),
        ).fetchone()
        if liked:
            connection.execute(
                "DELETE FROM project_likes WHERE project_id = ? AND voter_id = ?",
                (project_id, voter_id),
            )
            new_state = False
        else:
            connection.execute(
                """INSERT OR IGNORE INTO project_likes (project_id, voter_id, created_at)
                   VALUES (?, ?, ?)""",
                (project_id, voter_id, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            new_state = connection.execute(
                "SELECT 1 FROM project_likes WHERE project_id = ? AND voter_id = ?",
                (project_id, voter_id),
            ).fetchone() is not None
        connection.commit()
        return new_state
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def add_comment(
    project_id: str,
    body: str,
    author: str = "",
    database: Path = PROJECTS_DB,
) -> int:
    clean_body = body.strip()
    clean_author = author.strip()[:80] or "Anonym"
    if not clean_body:
        raise ValueError("Bitte gib einen Kommentar ein.")
    if len(clean_body) > 2000:
        raise ValueError("Kommentare dürfen höchstens 2000 Zeichen lang sein.")

    connection = _connect(database)
    try:
        exists = connection.execute(
            "SELECT 1 FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if exists is None:
            raise ValueError("Dieses Projekt wurde nicht gefunden.")
        cursor = connection.execute(
            """INSERT INTO project_comments (project_id, author, body, created_at)
               VALUES (?, ?, ?, ?)""",
            (
                project_id,
                clean_author,
                clean_body,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
        connection.commit()
        return int(cursor.lastrowid)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def load_comments(project_id: str, database: Path = PROJECTS_DB) -> list[dict]:
    if not database.exists():
        return []
    connection = _connect(database)
    try:
        rows = connection.execute(
            """SELECT id, author, body, created_at FROM project_comments
               WHERE project_id = ? ORDER BY created_at DESC, id DESC""",
            (project_id,),
        ).fetchall()
    finally:
        connection.close()
    return [dict(row) for row in rows]


def delete_project(project_id: str, author: str, database: Path = PROJECTS_DB) -> bool:
    """Delete a project only when its saved author matches the signed-in user."""
    clean_author = author.strip().lower()
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT author FROM projects WHERE id = ?", (project_id,)).fetchone()
        if row is None or str(row["author"] or "").strip().lower() != clean_author:
            connection.rollback()
            return False
        connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# AI evaluation feedback storage (kept separate from public projects)
AI_FEEDBACK_DB = PROJECTS_DB.with_name("ai_feedback.sqlite3")

def save_ai_feedback(*, original_label: str, corrected_label: str, confidence: float, reason: str, username: str, image_hash: str = "", database: Path = AI_FEEDBACK_DB) -> None:
    connection = sqlite3.connect(database)
    try:
        connection.execute("""CREATE TABLE IF NOT EXISTS ai_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            original_label TEXT NOT NULL, corrected_label TEXT NOT NULL, confidence REAL NOT NULL,
            reason TEXT, username TEXT, image_hash TEXT NOT NULL DEFAULT '')""")
        columns = {row[1] for row in connection.execute("PRAGMA table_info(ai_feedback)")}
        if "image_hash" not in columns:
            connection.execute("ALTER TABLE ai_feedback ADD COLUMN image_hash TEXT NOT NULL DEFAULT ''")
        connection.execute("INSERT INTO ai_feedback (original_label, corrected_label, confidence, reason, username, image_hash) VALUES (?, ?, ?, ?, ?, ?)",
            (original_label, corrected_label, float(confidence), reason.strip(), username, image_hash))
        connection.commit()
    finally: connection.close()

def get_ai_feedback_summary(database: Path = AI_FEEDBACK_DB):
    import sqlite3
    if not database.exists(): return []
    connection=sqlite3.connect(database)
    try:
        connection.execute("""CREATE TABLE IF NOT EXISTS ai_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            original_label TEXT NOT NULL, corrected_label TEXT NOT NULL, confidence REAL NOT NULL,
            reason TEXT, username TEXT)""")
        return connection.execute("SELECT original_label, corrected_label, confidence, reason, created_at FROM ai_feedback ORDER BY id DESC").fetchall()
    finally: connection.close()


def get_ai_feedback_for_image(image_hash: str, database: Path = AI_FEEDBACK_DB):
    if not database.exists() or not image_hash: return None
    connection = sqlite3.connect(database)
    try:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(ai_feedback)")}
        if "image_hash" not in columns: return None
        row = connection.execute("SELECT corrected_label FROM ai_feedback WHERE image_hash = ? ORDER BY id DESC LIMIT 1", (image_hash,)).fetchone()
        return row[0] if row else None
    finally: connection.close()
