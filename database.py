import sqlite3


def init_db():
    connection = sqlite3.connect("users.db")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS utilizatori (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            nume TEXT NOT NULL,
            prenume TEXT NOT NULL,
            nume_afisat TEXT NOT NULL,
            site_url TEXT,
            tip TEXT DEFAULT 'utilizator',
            timp_inregistrare TEXT NOT NULL,
            cale_imagine_profil TEXT
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    init_db()
    print("Baza de date a fost creata")