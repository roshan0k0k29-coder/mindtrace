from db.connection import get_connection

with get_connection() as conn:
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' ORDER BY table_name"
    ).fetchall()
    for (name,) in rows:
        print(name)