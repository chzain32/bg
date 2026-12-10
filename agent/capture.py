"""DXGI primary, GDI fallback. ROI stays at native pixels; 4:4:4 JPEG."""
import ctypes, io, os, hashlib
from ctypes import wintypes as w
from PIL import Image
u32, g32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
SRCCOPY, DIB = 0x00CC0020, 0
class BIH(ctypes.Structure):
    _fields_ = [("s", w.DWORD), ("w", w.LONG), ("h", w.LONG), ("p", w.WORD),
                ("b", w.WORD), ("c", w.DWORD), ("si", w.DWORD), ("xp", w.LONG),
                ("yp", w.LONG), ("cu", w.DWORD), ("ci", w.DWORD)]
class BI(ctypes.Structure):
    _fields_ = [("h", BIH), ("col", w.DWORD * 3)]

u32.GetDesktopWindow.restype = w.HWND
u32.GetWindowDC.argtypes = [w.HWND]
u32.GetWindowDC.restype = w.HDC
u32.ReleaseDC.argtypes = [w.HWND, w.HDC]
u32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
g32.CreateCompatibleDC.argtypes = [w.HDC]
g32.CreateCompatibleDC.restype = w.HDC
g32.CreateDIBSection.argtypes = [w.HDC, ctypes.POINTER(BI), w.UINT,
    ctypes.POINTER(ctypes.c_void_p), w.HANDLE, w.DWORD]
g32.CreateDIBSection.restype = w.HBITMAP
g32.SelectObject.argtypes = [w.HDC, w.HGDIOBJ]
g32.SelectObject.restype = w.HGDIOBJ
g32.BitBlt.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    w.HDC, ctypes.c_int, ctypes.c_int, w.DWORD]
g32.DeleteObject.argtypes = [w.HGDIOBJ]
g32.DeleteDC.argtypes = [w.HDC]
class Grabber:
    def __init__(self, max_w=1500, quality=68):
        self.max_w, self.q = max_w, quality
        self.desktop = u32.GetDesktopWindow()
        self._sig = b""; self._miss = 0; self._dib = None; self._dib_size = (0, 0)
        self.mode = "gdi"; self.cam = None
        try:
            if os.environ.get('GHOST_NO_DXGI'): raise RuntimeError('forced gdi')
            import dxcam
            self.cam = dxcam.create(output_idx=0, output_color="RGB")
            if self.cam.grab() is None: raise RuntimeError('dxgi dead')
            self.mode = 'dxgi'
        except Exception:
            self.cam = None
    def size(self):
        r = w.RECT(); u32.GetWindowRect(self.desktop, ctypes.byref(r))
        return r.right - r.left, r.bottom - r.top
    def _make_dib(self, sdc, sw, sh):
        bi = BI(); bi.h.s = ctypes.sizeof(BIH); bi.h.w, bi.h.h = sw, -sh
        bi.h.p, bi.h.b = 1, 32
        bits = ctypes.c_void_p()
        bmp = g32.CreateDIBSection(sdc, ctypes.byref(bi), DIB, ctypes.byref(bits), None, 0)
        mdc = g32.CreateCompatibleDC(sdc); g32.SelectObject(mdc, bmp)
        self._dib = (bmp, mdc, bits); self._dib_size = (sw, sh)
    def _full(self):
        sw, sh = self.size()
        sdc = u32.GetWindowDC(self.desktop)
        if self._dib is None or self._dib_size != (sw, sh):
            self._make_dib(sdc, sw, sh)
        bmp, mdc, bits = self._dib
        g32.BitBlt(mdc, 0, 0, sw, sh, sdc, 0, 0, SRCCOPY)
        if not bits:
            raise RuntimeError('CreateDIBSection failed')
        buf = ctypes.string_at(bits, sw * sh * 4)
        u32.ReleaseDC(self.desktop, sdc)
        if len(buf) < sw * sh * 4:
            raise RuntimeError('dib short %d' % len(buf))
        return Image.frombytes('RGB', (sw, sh), buf, 'raw', 'BGRX', 0, 1)
    def frame(self, roi=None, quality=None, force=False):
        img = None
        if self.cam is not None:
            try:
                a = self.cam.grab()
                if a is not None:
                    img = Image.fromarray(a); self._miss = 0
                else:
                    self._miss += 1
            except Exception:
                self._miss += 1
        if img is None and (self.cam is None or self._miss >= 5):
            img = self._full(); self.mode = "gdi"; self._miss = 0
        if img is None: return None
        if roi:
            x, y, ww, hh = (int(v) for v in roi)
            img = img.crop((x, y, x + max(ww, 1), y + max(hh, 1)))
        if img.width > self.max_w:
            img = img.resize((self.max_w, round(img.height * self.max_w / img.width)), Image.LANCZOS)
        b = io.BytesIO()
        img.save(b, "JPEG", quality=int(quality or self.q), subsampling=0)
        d = b.getvalue()
        sig = hashlib.blake2b(d, digest_size=8).digest()
        if sig == self._sig and not force: return None
        self._sig = sig
        return d


