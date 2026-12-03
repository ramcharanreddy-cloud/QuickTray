from heapq import nlargest
from pathlib import Path

from PySide6.QtCore import QObject, QSize, Qt, Signal, Slot
from PySide6.QtGui import QImageReader

from core.security import ALLOWED, local_path, safe_file


class ScanWorker(QObject):
    finished = Signal(object)
    @staticmethod
    def scan(folders, favourites, previous):
        found={}
        for folder in folders:
            try:
                if not local_path(folder): continue
                for p in folder.iterdir():
                    try:
                        if p.suffix.lower() not in ALLOWED or not safe_file(p):
                            continue
                        info = p.stat()
                        found[str(p)] = max(
                            getattr(info, "st_birthtime", info.st_ctime),
                            info.st_mtime
                        )
                    except OSError: pass
            except OSError: pass
        pinned=[(p,found.get(p,0)) for p in favourites if Path(p).suffix.lower() in ALLOWED and safe_file(p)]
        favourite_paths = set(favourites)
        recent = pinned + nlargest(
            30,
            ((p, t) for p, t in found.items()
             if p not in favourite_paths),
            key=lambda x: (x[1], x[0])
        )
        images={}
        for path,stamp in recent:
            if previous.get(path)==stamp: continue
            if Path(path).suffix.lower() not in ('.png','.jpg','.jpeg','.bmp','.webp','.gif'): continue
            try:
                if safe_file(path) and Path(path).stat().st_size <= 20*1024*1024:
                    reader=QImageReader(path); size=reader.size()
                    if size.isValid() and size.width()*size.height() <= 16000000:
                        reader.setScaledSize(size.scaled(QSize(76,60),Qt.AspectRatioMode.KeepAspectRatio))
                        img=reader.read()
                        if not img.isNull(): images[path]=img
            except OSError: pass
        return recent,images,tuple(found)
    @Slot(object)
    def run(self, request):
        folders,favourites,previous=request
        try: result=self.scan(folders,favourites,previous)
        except Exception:
            import traceback
            traceback.print_exc()
            result = None
        self.finished.emit((folders,favourites,result))
