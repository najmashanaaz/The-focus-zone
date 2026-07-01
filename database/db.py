import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(__file__), 'study_helper.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Folders
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS folders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    )
    ''')
    
    # 2. Saved Notes
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS saved_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        folder_id INTEGER,
        title TEXT NOT NULL,
        raw_text TEXT NOT NULL,
        summary_short TEXT,
        summary_medium TEXT,
        summary_detailed TEXT,
        explain_10 TEXT,
        flashcards TEXT, -- JSON string of [{front: 'Q', back: 'A'}]
        date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(folder_id) REFERENCES folders(id) ON DELETE SET NULL
    )
    ''')
    
    # 3. Quiz Results
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS quiz_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        note_id INTEGER,
        score INTEGER,
        total_questions INTEGER,
        accuracy REAL,
        time_taken INTEGER, -- in seconds
        analysis_feedback TEXT,
        date_taken TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(note_id) REFERENCES saved_notes(id) ON DELETE CASCADE
    )
    ''')
    
    # 4. Settings
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    ''')
    
    # 5. Chat Sessions
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 6. Chat Messages
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
    )
    ''')
    
    # Insert default settings if they don't exist
    default_settings = [
        ('theme', 'light'),
        ('font_size', 'medium'),
        ('summary_length', 'medium'),
        ('quiz_timer', '10'),
        ('api_key', '')
    ]
    for key, val in default_settings:
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, val))
        
    conn.commit()
    conn.close()

# --- FOLDER OPERATIONS ---
def get_folders():
    conn = get_db_connection()
    folders = conn.execute("SELECT * FROM folders ORDER BY name").fetchall()
    conn.close()
    return [dict(f) for f in folders]

def create_folder(name):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO folders (name) VALUES (?)", (name.strip(),))
        conn.commit()
        folder_id = cursor.lastrowid
        conn.close()
        return folder_id
    except sqlite3.IntegrityError:
        conn.close()
        return None

def delete_folder(folder_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
    conn.commit()
    conn.close()

# --- NOTES OPERATIONS ---
def create_note(title, raw_text, folder_id=None, summary_short=None, summary_medium=None, summary_detailed=None, explain_10=None, flashcards=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO saved_notes (title, raw_text, folder_id, summary_short, summary_medium, summary_detailed, explain_10, flashcards)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (title.strip(), raw_text, folder_id, summary_short, summary_medium, summary_detailed, explain_10, flashcards))
    conn.commit()
    note_id = cursor.lastrowid
    conn.close()
    return note_id

def update_note(note_id, title=None, raw_text=None, folder_id=None, summary_short=None, summary_medium=None, summary_detailed=None, explain_10=None, flashcards=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    # Build query dynamically
    fields = []
    values = []
    if title is not None:
        fields.append("title = ?")
        values.append(title.strip())
    if raw_text is not None:
        fields.append("raw_text = ?")
        values.append(raw_text)
    if folder_id is not None:
        fields.append("folder_id = ?")
        values.append(folder_id if folder_id != -1 else None)
    if summary_short is not None:
        fields.append("summary_short = ?")
        values.append(summary_short)
    if summary_medium is not None:
        fields.append("summary_medium = ?")
        values.append(summary_medium)
    if summary_detailed is not None:
        fields.append("summary_detailed = ?")
        values.append(summary_detailed)
    if explain_10 is not None:
        fields.append("explain_10 = ?")
        values.append(explain_10)
    if flashcards is not None:
        fields.append("flashcards = ?")
        values.append(flashcards)
        
    if fields:
        values.append(note_id)
        query = f"UPDATE saved_notes SET {', '.join(fields)} WHERE id = ?"
        cursor.execute(query, values)
        conn.commit()
    conn.close()

def get_notes(folder_id=None, search_query=None):
    conn = get_db_connection()
    query = "SELECT sn.*, f.name as folder_name FROM saved_notes sn LEFT JOIN folders f ON sn.folder_id = f.id"
    conditions = []
    params = []
    
    if folder_id is not None:
        conditions.append("sn.folder_id = ?")
        params.append(folder_id)
        
    if search_query:
        conditions.append("(sn.title LIKE ? OR sn.raw_text LIKE ?)")
        params.append(f"%{search_query}%")
        params.append(f"%{search_query}%")
        
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
        
    query += " ORDER BY sn.date_created DESC"
    notes = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(n) for n in notes]

def get_note_by_id(note_id):
    conn = get_db_connection()
    note = conn.execute("SELECT sn.*, f.name as folder_name FROM saved_notes sn LEFT JOIN folders f ON sn.folder_id = f.id WHERE sn.id = ?", (note_id,)).fetchone()
    conn.close()
    return dict(note) if note else None

def delete_note(note_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM saved_notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()

# --- QUIZ OPERATIONS ---
def save_quiz_result(note_id, score, total_questions, accuracy, time_taken, analysis_feedback):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO quiz_results (note_id, score, total_questions, accuracy, time_taken, analysis_feedback)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (note_id, score, total_questions, accuracy, time_taken, analysis_feedback))
    conn.commit()
    result_id = cursor.lastrowid
    conn.close()
    return result_id

def get_quiz_results(note_id=None):
    conn = get_db_connection()
    query = "SELECT qr.*, sn.title as note_title FROM quiz_results qr JOIN saved_notes sn ON qr.note_id = sn.id"
    params = []
    if note_id is not None:
        query += " WHERE qr.note_id = ?"
        params.append(note_id)
    query += " ORDER BY qr.date_taken DESC"
    results = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in results]

# --- SETTINGS OPERATIONS ---
def get_settings():
    conn = get_db_connection()
    settings = conn.execute("SELECT * FROM settings").fetchall()
    conn.close()
    return {s['key']: s['value'] for s in settings}

def save_setting(key, value):
    conn = get_db_connection()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

def get_setting(key, default=None):
    conn = get_db_connection()
    setting = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return setting['value'] if setting else default

# --- CHAT OPERATIONS ---
def get_chat_sessions():
    conn = get_db_connection()
    sessions = conn.execute("SELECT * FROM chat_sessions ORDER BY updated_at DESC").fetchall()
    conn.close()
    return [dict(s) for s in sessions]

def create_chat_session(title):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chat_sessions (title) VALUES (?)", (title.strip(),))
    conn.commit()
    session_id = cursor.lastrowid
    conn.close()
    return session_id

def delete_chat_session(session_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()

def get_chat_messages(session_id):
    conn = get_db_connection()
    messages = conn.execute("SELECT * FROM chat_messages WHERE session_id = ? ORDER BY timestamp ASC", (session_id,)).fetchall()
    conn.close()
    return [dict(m) for m in messages]

def add_chat_message(session_id, role, content):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chat_messages (session_id, role, content) VALUES (?, ?, ?)", (session_id, role, content))
    cursor.execute("UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()

def clear_session_messages(session_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()
