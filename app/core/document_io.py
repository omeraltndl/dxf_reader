"""
Belge dosya I/O — .dcad formatı + son kullanılan dosyalar
"""

import json
import os
import logging
from pathlib import Path
from typing import List

from app.models import Document

logger = logging.getLogger(__name__)


class DocumentIOError(Exception):
    pass


def save_document(doc: Document, path: str):
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc.to_dict(), f, indent=2, ensure_ascii=False)
        tmp.replace(p)
        doc.file_path = str(p)
        doc.mark_saved()
        RecentFiles.add(str(p))
    except Exception as e:
        raise DocumentIOError(f"Kaydedilemedi: {e}") from e


def load_document(path: str) -> Document:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("format") != "dcad":
            raise DocumentIOError("Geçersiz dosya formatı")
        doc = Document.from_dict(data)
        doc.file_path = path
        doc.mark_saved()
        RecentFiles.add(path)
        return doc
    except FileNotFoundError:
        raise DocumentIOError(f"Dosya bulunamadı: {path}")
    except json.JSONDecodeError as e:
        raise DocumentIOError(f"Bozuk dosya: {e}") from e
    except Exception as e:
        raise DocumentIOError(f"Yüklenemedi: {e}") from e


class RecentFiles:
    MAX = 12
    PATH = Path.home() / ".dxf_cad_pro_recent.json"

    @classmethod
    def get_all(cls) -> List[str]:
        if not cls.PATH.exists():
            return []
        try:
            with open(cls.PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return [p for p in data.get("files", []) if os.path.exists(p)]
        except Exception:
            return []

    @classmethod
    def add(cls, path: str):
        try:
            path = str(Path(path).resolve())
            files = cls.get_all()
            if path in files:
                files.remove(path)
            files.insert(0, path)
            files = files[:cls.MAX]
            with open(cls.PATH, "w", encoding="utf-8") as f:
                json.dump({"files": files}, f, indent=2)
        except Exception:
            pass

    @classmethod
    def clear(cls):
        try:
            if cls.PATH.exists():
                cls.PATH.unlink()
        except Exception:
            pass
