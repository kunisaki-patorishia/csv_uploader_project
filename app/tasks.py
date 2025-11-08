import csv
import os
from .celery_worker import celery_app
from .database import SessionLocal
from .models import Upload, Product, UploadStatus
from sqlalchemy import insert, func
from .utils import ensure_utf8_bytes
from sqlalchemy.orm import Session
from io import BytesIO
import traceback

@celery_app.task(bind=True)
def process_upload(self, upload_id: int):
    db: Session = SessionLocal()
    try:
        upload = db.query(Upload).get(upload_id)
        if not upload:
            db.close()
            return
        
        # update status
        upload.status = UploadStatus.processing
        db.commit()

        # read file
        path = upload.filepath
        with open(path, "rb") as f:
            raw = f.read()
        
        raw = ensure_utf8_bytes(raw)
        text_io = BytesIO(raw)
        text_stream = text_io.read().decode("utf-8", errors="replace").splitlines()
        
        reader = csv.DictReader(text_stream)
        rows = list(reader)
        rows_processed = 0
        
        for r in rows:
            unique_key = r.get("UNIQUE_KEY") or r.get("unique_key")
            if not unique_key:
                continue
            
            # map fields (strip whitespace)
            def clean(v):
                return v.strip() if isinstance(v, str) else v
            
            product_data = {
                "UNIQUE_KEY": clean(r.get("UNIQUE_KEY") or r.get("unique_key") or ""),
                "PRODUCT_TITLE": clean(r.get("PRODUCT_TITLE") or r.get("product_title") or ""),
                "PRODUCT_DESCRIPTION": clean(r.get("PRODUCT_DESCRIPTION") or r.get("product_description") or ""),
                "STYLE": clean(r.get("STYLE#") or r.get("STYLE") or r.get("style#") or r.get("style") or ""),
                "SANMAR_MAINFRAME_COLOR": clean(r.get("SANMAR_MAINFRAME_COLOR") or r.get("sanmar_mainframe_color") or ""),
                "SIZE": clean(r.get("SIZE") or r.get("size") or ""),
                "COLOR_NAME": clean(r.get("COLOR_NAME") or r.get("color_name") or ""),
                "PIECE_PRICE": None
            }
            
            price_raw = (r.get("PIECE_PRICE") or r.get("piece_price") or "").replace("$", "").replace(",", "").strip()
            try:
                product_data["PIECE_PRICE"] = float(price_raw) if price_raw != "" else None
            except:
                product_data["PIECE_PRICE"] = None

            # Upsert using SQLAlchemy core
            stmt = insert(Product).values(**product_data)
            stmt = stmt.on_conflict_do_update(
                index_elements=["UNIQUE_KEY"],
                set_={
                    "PRODUCT_TITLE": stmt.excluded.PRODUCT_TITLE,
                    "PRODUCT_DESCRIPTION": stmt.excluded.PRODUCT_DESCRIPTION,
                    "STYLE": stmt.excluded.STYLE,
                    "SANMAR_MAINFRAME_COLOR": stmt.excluded.SANMAR_MAINFRAME_COLOR,
                    "SIZE": stmt.excluded.SIZE,
                    "COLOR_NAME": stmt.excluded.COLOR_NAME,
                    "PIECE_PRICE": stmt.excluded.PIECE_PRICE,
                }
            )
            db.execute(stmt)
            rows_processed += 1

        # Update upload record with success
        upload.rows_processed = rows_processed
        upload.status = UploadStatus.completed
        upload.processed_at = func.now()
        db.commit()
        
    except Exception as e:
        # record failure
        tb = traceback.format_exc()
        upload = db.query(Upload).get(upload_id)
        if upload:
            upload.status = UploadStatus.failed
            upload.error = str(e)[:500] + "\n" + tb[:1000]  # Limit error length
            db.commit()
    finally:
        db.close()