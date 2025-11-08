import os
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from .database import SessionLocal, engine, Base
from .models import Upload, UploadStatus
from .schemas import UploadOut
from .celery_worker import celery_app
from .tasks import process_upload
import shutil
import uuid

# create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="CSV Uploader")

# Create static directory if it doesn't exist
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)

# serve static UI
app.mount("/static", StaticFiles(directory=static_dir), name="static")

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

def get_db():
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

@app.post("/upload", response_model=UploadOut)
async def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # accept only CSVs
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")

    # generate unique filepath so re-uploading same file name is safe
    filename = f"{uuid.uuid4().hex}_{file.filename}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    # save to disk
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # create upload record
    upload = Upload(
        filename=file.filename,
        filepath=filepath,
        status=UploadStatus.pending
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)

    # enqueue background job
    process_upload.delay(upload.id)

    return upload

@app.get("/uploads", response_model=list[UploadOut])
def list_uploads(db: Session = Depends(get_db)):
    uploads = db.query(Upload).order_by(Upload.created_at.desc()).all()
    return uploads

@app.get("/", response_class=HTMLResponse)
def home():
    # return the static UI
    html_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        # Fallback HTML if static file doesn't exist
        return """
        <html>
            <body>
                <h1>CSV Uploader</h1>
                <p>Static files not found. Please check the static directory.</p>
            </body>
        </html>
        """
