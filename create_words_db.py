import sqlite3
import re
DB = "bot.db"

def clean_definition(text: str) -> str:
    # убираем мусор типа [phonetics], _a., _n., и т.п.
    if not text:
        return ""

    # text = text.replace("_a.", "")
    # text = text.replace("_n.", "")
    # text = text.replace("_attr.", "")
    # text = text.replace("_gr.", "")
    # text = text.replace("_перен.", "")
    # text = text.replace("_разг.", "")
    # text = text.replace("_книж.", "")
    #
    # text = re.sub(r'_\w+\.?', '', text)  # удаляет _a., _n., _pl., _воен. и т.д.

    return text.strip()


def init_words_db_from_text(file_path: str):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS words")

    cur.execute("""
        CREATE TABLE words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            english TEXT UNIQUE,
            russian TEXT
        )
    """)

    inserted = 0

    with open(file_path, "r", encoding="utf-8") as f:

        for line in f:

            line = line.strip()

            # пропускаем заголовок
            if line.startswith("Word,Definition"):
                continue

            if not line:
                continue

            # делим только по первой запятой!
            parts = line.split(",", 1)

            if len(parts) != 2:
                continue

            word = parts[0].strip().strip('"')
            definition = parts[1].strip().strip('"')

            definition = clean_definition(definition)

            if not word:
                continue

            try:
                cur.execute("""
                    INSERT OR IGNORE INTO words (english, russian)
                    VALUES (?, ?)
                """, (word, definition))

                inserted += 1

            except Exception as e:
                print("ERROR:", e)

    conn.commit()
    conn.close()

    print("DONE")
    print("Inserted:", inserted)


if __name__ == "__main__":
    init_words_db_from_text("dict.csv")