import sqlite3
import time
from fastapi import FastAPI, UploadFile, File, Form # type: ignore
from fastapi.middleware.cors import CORSMiddleware # type: ignore
from fastapi.staticfiles import StaticFiles # type: ignore
from compare import compare_with_reference

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/reference", StaticFiles(directory="reference_images"), name="reference")

def init_db():
    conn = sqlite3.connect("referrals.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            age INTEGER, sex TEXT, smoking TEXT, alcohol TEXT, betel TEXT,
            result TEXT, matched_category TEXT, similarity REAL,
            status TEXT DEFAULT 'Pending Sync', created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.post("/analyze")
async def analyze(
    image: UploadFile = File(...),
    age: int = Form(...),
    sex: str = Form(...),
    smoking: str = Form(...),
    alcohol: str = Form(...),
    betel: str = Form(...),
):
    start = time.time()
    img_bytes = await image.read()
    comparison = compare_with_reference(img_bytes)
    latency_ms = round((time.time() - start) * 1000, 1)

    if comparison["status"] == "refer":
        conn = sqlite3.connect("referrals.db")
        conn.execute(
            """INSERT INTO referrals
               (age, sex, smoking, alcohol, betel, result, matched_category, similarity, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (
                age, sex, smoking, alcohol, betel,
                "Refer", comparison["matched_category"], comparison["similarity_score"],
            ),
        )
        conn.commit()
        conn.close()

    return {**comparison, "inference_ms": latency_ms}

@app.get("/referrals")
def get_referrals():
    conn = sqlite3.connect("referrals.db")
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM referrals ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]
import os

@app.get("/references")
def list_references():
    items = []
    for category in ["benign", "opmd", "suspicious"]:
        folder = os.path.join("reference_images", category)
        if not os.path.exists(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                items.append({
                    "category": category,
                    "filename": fname,
                    "url": f"/reference/{category}/{fname}",
                })
    return items
@app.post("/referrals/{ref_id}/sync")
def mark_synced(ref_id: int):
    conn = sqlite3.connect("referrals.db")
    conn.execute("UPDATE referrals SET status = 'Synced to Hospital' WHERE id = ?", (ref_id,))
    conn.commit()
    conn.close()
    return {"status": "ok"}
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)