import sqlite3,csv,os,threading
import tkinter as tk
from tkinter import ttk

#Database 
DB = "offline.db"

conn = sqlite3.connect(DB, check_same_thread=False)
cur = conn.cursor()

# cache
cache = {}

#klasördeki tüm csv dosyalarını bul

files = [f for f in os.listdir() if f.endswith(".csv")]

print("📁 Bulunan CSV dosyaları:", files)


#fts tablosu (google arama motoru) :için buna ihtiyacımız var

cur.execute("CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(content)")


#tüm .csv dosyalarını içe aktar
def import_all():
    cur.execute("BEGIN TRANSACTION")

    for file in files:
        table = file.replace(".csv", "")

        print(f"⚡ Import: {file}")

        cur.execute(f"DROP TABLE IF EXISTS '{table}'")

        with open(file, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)

            try:
                header = next(reader)
            except:
                continue

            cols = ", ".join([f'"{h}" TEXT' for h in header])

            cur.execute(f'CREATE TABLE "{table}" ({cols})')

            batch = []

            for row in reader:
                row = row + [""] * (len(header) - len(row))
                batch.append(tuple(row))

                # FTS insert (search engine)
                text = " ".join(row)
                cur.execute("INSERT INTO fts (content) VALUES (?)", (text,))

                if len(batch) >= 2000:
                    q = ",".join(["?"] * len(header))
                    cur.executemany(f'INSERT INTO "{table}" VALUES ({q})', batch)
                    batch = []

            if batch:
                q = ",".join(["?"] * len(header))
                cur.executemany(f'INSERT INTO "{table}" VALUES ({q})', batch)

    conn.commit()
    print("✔ Import tamamlandı ")
    print("Hadi Eğlence Başlasın ")

threading.Thread(target=import_all, daemon=True).start()

#GUI kısmı kodları:
root = tk.Tk()
root.title("Offline Search Engine PRO")
root.geometry("1000x600")

# arama kutusu
entry = tk.Entry(root, font=("Arial", 14))
entry.pack(fill="x", padx=10, pady=10)

# treeview
tree = ttk.Treeview(root)
tree.pack(fill="both", expand=True)
tree["columns"] = ("result",)
tree.heading("#0", text="")
tree.heading("result", text="Sonuç")
tree.column("#0", width=0, stretch=False)
tree.column("result", width=900)

# arama fonksiyonu:
def do_search(event=None):
    q = entry.get().strip()

    if not q:
        return
    if q in cache:
        results = cache[q]
    else:
        cur.execute(
            "SELECT content FROM fts WHERE content MATCH ? LIMIT 50",
            (q,)
        )
        results = cur.fetchall()
        cache[q] = results

    tree.delete(*tree.get_children())
    for r in results:
        tree.insert("", "end", values=(r[0],))

# canlı arama 
entry.bind("<KeyRelease>", do_search)
root.mainloop()
