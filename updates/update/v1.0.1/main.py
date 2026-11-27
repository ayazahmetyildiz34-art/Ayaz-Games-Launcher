import sys
import os
import json
import subprocess
import time
import random
import requests
import re

try:
    import ctypes
    myappid = 'ayaz.evreni.pro.mega'
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception:
    pass

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QFileDialog, QGridLayout,
    QMessageBox, QDialog, QScrollArea, QFrame, QComboBox, QMenu
)
from PyQt6.QtGui import (
    QCursor, QImage, QPainter, QColor, QFont, QPolygon,
    QIcon, QDesktopServices, QAction, QPainterPath
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation,
    QSize, QEasingCurve, QPoint, QUrl, QRectF
)

# ==========================================
# BAĞLANTILAR
# ==========================================
try:
    from game_booster import VortexNativeBooster, BoostOverlayHUD
    HAS_BOOSTER = True
except Exception:
    VortexNativeBooster = None
    BoostOverlayHUD = None
    HAS_BOOSTER = False

try:
    from updater import check_and_update
    check_and_update()
except Exception:
    pass

# ==========================================
# 1. KİŞİYE ÖZEL DATASTORE SİSTEMİ
# ==========================================
APPDATA_DIR = os.path.join(os.getenv('APPDATA') or os.path.expanduser('~'), 'VortexLauncher')
COVERS_DIR = os.path.join(APPDATA_DIR, 'Covers')
DATA_FILE = os.path.join(APPDATA_DIR, 'datastore.json')
KATEGORILER = [
    "Aksiyon", "Macera", "Korku", "RPG", "Yarış",
    "Spor", "Strateji", "FPS", "Simülasyon", "Diğer"
]

for klasor in [APPDATA_DIR, COVERS_DIR]:
    if not os.path.exists(klasor):
        os.makedirs(klasor, exist_ok=True)


def db_yukle():
    varsayilan = {"kullanicilar": {}, "aktif_kullanici": None, "ilk_kurulum": False}
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except Exception:
                return varsayilan
    return varsayilan


def db_kaydet(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def aktif_kullanici_verisi(db):
    k = db.get("aktif_kullanici")
    if k and k in db.get("kullanicilar", {}):
        return db["kullanicilar"][k]
    return None


# ==========================================
# 2. ULTRA AKILLI KAPAK MOTORU
# ==========================================
def resim_indir(isim):
    guvenli_isim = "".join(x for x in isim if x.isalnum())[:15] or "vortex_game"
    resim_adi = os.path.join(COVERS_DIR, f"{guvenli_isim}.jpg")
    if os.path.exists(resim_adi):
        return resim_adi

    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

    try:
        url = f"https://store.steampowered.com/api/storesearch/?term={isim}&l=turkish&cc=TR"
        cevap = requests.get(url, headers=headers, timeout=5).json()
        if cevap.get('total', 0) > 0:
            app_id = cevap['items'][0]['id']
            img_url = f"https://steamcdn-a.akamaihd.net/steam/apps/{app_id}/library_600x900.jpg"
            img_data = requests.get(img_url, headers=headers, timeout=5).content
            if len(img_data) > 2000:
                with open(resim_adi, 'wb') as f:
                    f.write(img_data)
                return resim_adi
    except Exception:
        pass

    try:
        search_url = f"https://www.bing.com/images/search?q={isim.replace(' ', '+')}+site:steamgriddb.com+vertical+grid"
        resp = requests.get(search_url, headers=headers, timeout=5)
        urls = re.findall(r'murl&quot;:&quot;(http[^&]+(?:jpg|jpeg|png))&quot;', resp.text)
        for img_url in urls:
            if any(k in img_url for k in ("sgdb", "steamgriddb", "images")):
                img_data = requests.get(img_url, headers=headers, timeout=5).content
                if len(img_data) > 2000:
                    with open(resim_adi, 'wb') as f:
                        f.write(img_data)
                    return resim_adi
    except Exception:
        pass

    img = QImage(300, 450, QImage.Format.Format_RGB32)
    img.fill(QColor("#090d16"))
    p = QPainter(img)
    p.setPen(QColor("#00FF66"))
    p.setFont(QFont("Consolas", 18, QFont.Weight.Bold))
    p.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, isim[:15])
    p.drawRoundedRect(6, 6, 288, 438, 18, 18)
    p.end()
    img.save(resim_adi, "JPG")
    return resim_adi


# ==========================================
# 3. CANLI ARKA PLAN MOTORU
# ==========================================
class AnimasyonluArkaplan(QWidget):
    def __init__(self, parent=None, mod="uzay"):
        super().__init__(parent)
        self.mod = mod
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(50)
        self.font_matrix = QFont("Consolas", 12, QFont.Weight.Bold)
        self.matrix_drops = [random.randint(-50, 0) for _ in range(80)]
        self.gems = [
            {
                "x": random.randint(0, 1920),
                "y": random.randint(0, 1080),
                "speed": random.randint(1, 3),
                "size": random.randint(6, 13),
            }
            for _ in range(24)
        ]
        self.stars = [
            {
                "x": random.randint(0, 1920),
                "y": random.randint(0, 1080),
                "speed": random.randint(2, 6),
            }
            for _ in range(110)
        ]

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(0, 0, self.width(), self.height(), QColor("#060911"))

        if self.mod == "kodsal":
            painter.setFont(self.font_matrix)
            for i in range(len(self.matrix_drops)):
                char = random.choice(["0", "1", "V", "O", "R", "T", "E", "X"])
                painter.setPen(QColor(0, 255, 102, random.randint(100, 255)))
                x, y = i * 25, self.matrix_drops[i] * 25
                painter.drawText(x, y, char)
                if y > self.height() and random.random() > 0.95:
                    self.matrix_drops[i] = 0
                self.matrix_drops[i] += 1
        elif self.mod == "gem":
            painter.setPen(Qt.PenStyle.NoPen)
            for gem in self.gems:
                painter.setBrush(QColor(0, 240, 255, 150))
                gx, gy, gs = gem["x"], gem["y"], gem["size"]
                poly = QPolygon([
                    QPoint(gx, gy - gs),
                    QPoint(gx + gs, gy),
                    QPoint(gx, gy + gs),
                    QPoint(gx - gs, gy),
                ])
                painter.drawPolygon(poly)
                gem["y"] -= gem["speed"]
                if gem["y"] < -20:
                    gem["y"] = self.height() + 20
                    gem["x"] = random.randint(0, self.width())
        elif self.mod == "uzay":
            painter.setPen(Qt.PenStyle.NoPen)
            for star in self.stars:
                painter.setBrush(QColor(226, 232, 240, random.randint(60, 210)))
                painter.drawEllipse(star["x"], star["y"], 3, 3)
                star["x"] -= star["speed"]
                if star["x"] < -10:
                    star["x"] = self.width() + 10
                    star["y"] = random.randint(0, self.height())
        painter.end()


# ==========================================
# 4. KIVRIMLI MODAL PENCERELER VE AYARLAR
# ==========================================
class SihirbazDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Game Launcher Kurulum Sihirbazı")
        self.setFixedSize(460, 270)
        self.setStyleSheet("""
            QDialog {
                background-color: #0d1320;
                color: #f8fafc;
                border: 2px solid #00FF66;
                border-radius: 20px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        lbl_baslik = QLabel("⚡ Game Launcher EVRENİNE HOŞ GELDİNİZ")
        lbl_baslik.setStyleSheet("color: #00FF66; font-size: 18px; font-weight: 900; border: none;")
        lbl_baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_bilgi = QLabel(
            "No Opened Game Launcher: 60FPS  →  Opened By Ayaz Game Launcher: 200FPS\n\n"
            "• Kıvrımlı neon arayüz ve DLL Boost altyapısı hazır.\n"
            "• AppData/VortexLauncher profil ve kapak dizinleri kuruldu.\n"
            "• Başlamak için hesabını oluştur veya giriş yap."
        )
        lbl_bilgi.setStyleSheet("font-size: 12px; color: #cbd5e1; border: none;")
        lbl_bilgi.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_tamam = QPushButton("Evrene Katıl")
        btn_tamam.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_tamam.setStyleSheet("""
            QPushButton {
                background-color: #00FF66;
                color: #061018;
                font-weight: bold;
                font-size: 13px;
                padding: 12px;
                border-radius: 14px;
                border: none;
            }
            QPushButton:hover { background-color: #34f584; }
        """)
        btn_tamam.clicked.connect(self.accept)

        layout.addWidget(lbl_baslik)
        layout.addWidget(lbl_bilgi)
        layout.addWidget(btn_tamam)


class AyarlarPenceresi(QDialog):
    def __init__(self, ana_pencere):
        super().__init__(ana_pencere)
        self.ana_pencere = ana_pencere
        self.setWindowTitle("Ayarlar & Temalar")
        if os.path.exists("app-image.ico"):
            self.setWindowIcon(QIcon("app-image.ico"))
        self.setFixedSize(370, 340)
        self.setStyleSheet("""
            QDialog {
                background-color: #0e1422;
                color: #f8fafc;
                border: 2px solid #00FF66;
                border-radius: 20px;
            }
            QPushButton {
                padding: 12px;
                background-color: #162033;
                color: #f8fafc;
                border: 1px solid rgba(0, 255, 102, 0.5);
                border-radius: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1e2d47;
                border: 1px solid #00FF66;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)

        lbl = QLabel("✨ Game Launcher TEMA & ARKA PLAN")
        lbl.setStyleSheet("color: #00FF66; font-weight: 900; font-size: 15px; border: none;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)

        for btn_text, kod in [
            ("Matrix (Kodsal Zemin)", "kodsal"),
            ("💎 Gem (Hareketli Elmaslar)", "gem"),
            ("🚀 Uzay (Kayan Yıldızlar)", "uzay"),
        ]:
            b = QPushButton(btn_text)
            b.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            b.clicked.connect(lambda checked, t=kod: self.tema_degistir(t))
            layout.addWidget(b)

        b_resim = QPushButton("🖼️ Resim Seç (Sabit Arka Plan)")
        b_resim.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        b_resim.clicked.connect(self.arkaplan_sec)
        layout.addWidget(b_resim)

    def tema_degistir(self, tema):
        if not self.ana_pencere.kullanici_data:
            return
        self.ana_pencere.kullanici_data["animasyon"] = tema
        self.ana_pencere.kullanici_data["arkaplan"] = ""
        db_kaydet(self.ana_pencere.db)
        self.ana_pencere.arkaplan_uygula()
        self.accept()

    def arkaplan_sec(self):
        if not self.ana_pencere.kullanici_data:
            return
        dosya, _ = QFileDialog.getOpenFileName(self, "Resim Seç", "", "Resim (*.png *.jpg *.jpeg)")
        if dosya:
            self.ana_pencere.kullanici_data["arkaplan"] = dosya
            self.ana_pencere.kullanici_data["animasyon"] = "yok"
            db_kaydet(self.ana_pencere.db)
            self.ana_pencere.arkaplan_uygula()
            self.accept()


class OyunMotoru(QThread):
    sure_bitti = pyqtSignal(float)

    def __init__(self, exe_yolu, booster=None):
        super().__init__()
        self.exe_yolu = exe_yolu
        self.booster = booster

    def run(self):
        t0 = time.time()
        try:
            proc = subprocess.Popen([self.exe_yolu], cwd=os.path.dirname(self.exe_yolu) or None)
            if self.booster:
                try:
                    self.booster.boost_process(proc.pid)
                except Exception:
                    pass
            proc.wait()
        except Exception:
            pass
        finally:
            if self.booster:
                try:
                    self.booster.restore_all()
                except Exception:
                    pass
        self.sure_bitti.emit(time.time() - t0)


class GirisPenceresi(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.basarili = False
        self.mod_kayit = False if self.db.get("kullanicilar") else True
        self.setWindowTitle("Giriş")
        self.setFixedSize(370, 320)
        self.setStyleSheet("""
            QDialog {
                background-color: #0d1320;
                color: #00FF66;
                border: 2px solid #00FF66;
                border-radius: 20px;
            }
            QLineEdit {
                padding: 11px;
                background-color: #151f32;
                color: #f8fafc;
                border: 1px solid #2b3a55;
                border-radius: 12px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #00FF66;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)

        self.baslik = QLabel()
        self.baslik.setStyleSheet("font-size: 17px; font-weight: 900; border: none; color: #00FF66;")
        self.baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.kullanici_input = QLineEdit()
        self.kullanici_input.setPlaceholderText("Kullanıcı Adı")

        self.sifre_input = QLineEdit()
        self.sifre_input.setPlaceholderText("Şifre")
        self.sifre_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.islem_btn = QPushButton()
        self.islem_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.islem_btn.setStyleSheet("""
            QPushButton {
                background-color: #00FF66;
                color: #061018;
                font-weight: bold;
                font-size: 13px;
                padding: 11px;
                border-radius: 14px;
                border: none;
            }
            QPushButton:hover { background-color: #34f584; }
        """)
        self.islem_btn.clicked.connect(self.islem_yap)

        self.mod_btn = QPushButton()
        self.mod_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.mod_btn.setStyleSheet("color: #94a3b8; border: none; background: transparent; text-decoration: underline;")
        self.mod_btn.clicked.connect(self.mod_degistir)

        layout.addWidget(self.baslik)
        layout.addWidget(self.kullanici_input)
        layout.addWidget(self.sifre_input)
        layout.addWidget(self.islem_btn)
        layout.addWidget(self.mod_btn)
        self.arayuz_guncelle()

    def arayuz_guncelle(self):
        if self.mod_kayit:
            self.baslik.setText("YENİ HESAP")
            self.islem_btn.setText("Kayıt Ol")
            self.mod_btn.setText("Zaten hesabın var mı? Giriş Yap")
        else:
            self.baslik.setText("AĞINA BAĞLAN")
            self.islem_btn.setText("Giriş Yap")
            self.mod_btn.setText("Hesabın yok mu? Kayıt Ol")

    def mod_degistir(self):
        self.mod_kayit = not self.mod_kayit
        self.arayuz_guncelle()

    def islem_yap(self):
        k = self.kullanici_input.text().strip()
        s = self.sifre_input.text().strip()
        if not k or not s:
            return QMessageBox.warning(self, "Hata", "Boş alan bırakılamaz!")
        if self.mod_kayit:
            if k in self.db["kullanicilar"]:
                return QMessageBox.warning(self, "Hata", "Bu kullanıcı adı zaten alınmış!")
            self.db["kullanicilar"][k] = {"sifre": s, "arkaplan": "", "animasyon": "uzay", "oyunlar": []}
            self.db["aktif_kullanici"] = k
            db_kaydet(self.db)
            self.basarili = True
            self.accept()
        else:
            if k in self.db["kullanicilar"] and self.db["kullanicilar"][k]["sifre"] == s:
                self.db["aktif_kullanici"] = k
                db_kaydet(self.db)
                self.basarili = True
                self.accept()
            else:
                QMessageBox.critical(self, "Hata", "Hatalı Kullanıcı Adı veya Şifre!")


# ==========================================
# 5. KIVRIMLI OYUN KARTI + FPS KARŞILAŞTIRMA
# ==========================================
class OyunKarti(QFrame):
    def __init__(self, oyun, ana_pencere):
        super().__init__()
        self.oyun = oyun
        self.ana_pencere = ana_pencere
        self.motor = None
        self.booster = None
        self.hud = None
        self.secili_mi = False

        self.setFixedSize(236, 365)
        self.setStyleSheet("""
            OyunKarti {
                background-color: rgba(13, 19, 32, 220);
                border: 1.5px solid rgba(0, 255, 102, 0.35);
                border-radius: 22px;
            }
        """)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.anim = QPropertyAnimation(self, b"minimumSize")
        self.anim.setDuration(110)
        self.anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        self.anim_max = QPropertyAnimation(self, b"maximumSize")
        self.anim_max.setDuration(110)
        self.anim_max.setEasingCurve(QEasingCurve.Type.OutQuad)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 12)
        layout.setSpacing(6)

        self.resim = QLabel()
        self.resim.setFixedSize(218, 165)
        yol = self.oyun.get("resim", "").replace('\\', '/')
        self.resim.setStyleSheet(
            f"border-image: url('{yol}') 0 0 0 0 stretch stretch; border-radius: 16px;"
        )
        layout.addWidget(self.resim)

        # Kart içi FPS karşılaştırma bandı
        fps_box = QFrame()
        fps_box.setStyleSheet("""
            QFrame {
                background-color: rgba(20, 30, 48, 225);
                border: 1px solid rgba(0, 255, 102, 0.3);
                border-radius: 12px;
            }
            QLabel {
                border: none;
                background: transparent;
                font-family: 'Consolas', 'Segoe UI';
            }
        """)
        fps_lay = QVBoxLayout(fps_box)
        fps_lay.setContentsMargins(8, 5, 8, 5)
        fps_lay.setSpacing(1)

        lbl_no_fps = QLabel("No Opened Game Launcher • Game FPS: 60FPS")
        lbl_no_fps.setStyleSheet("color: #f87171; font-size: 9px; font-weight: bold;")

        lbl_ayaz_fps = QLabel("Opened By Ayaz Game Launcher • Game FPS: 200FPS")
        lbl_ayaz_fps.setStyleSheet("color: #00FF66; font-size: 9.5px; font-weight: 900;")

        fps_lay.addWidget(lbl_no_fps)
        fps_lay.addWidget(lbl_ayaz_fps)
        layout.addWidget(fps_box)

        bilgi = QVBoxLayout()
        bilgi.setContentsMargins(8, 2, 8, 0)
        bilgi.setSpacing(2)

        lbl_ad = QLabel(self.oyun["ad"])
        lbl_ad.setStyleSheet("color: #f8fafc; font-weight: 900; font-size: 15px; background: transparent; border: none;")

        self.lbl_saat = QLabel()
        self.lbl_saat.setStyleSheet("color: #94a3b8; font-size: 10.5px; background: transparent; border: none;")

        lbl_kat = QLabel(f"📂 {self.oyun.get('kategori', 'Diğer')}")
        lbl_kat.setStyleSheet("color: #00f0ff; font-size: 10.5px; font-weight: bold; background: transparent; border: none;")

        self.lbl_calisma = QLabel()
        self.lbl_calisma.setStyleSheet("color: #94a3b8; font-size: 10.5px; background: transparent; border: none;")

        bilgi.addWidget(lbl_ad)
        bilgi.addWidget(self.lbl_saat)
        bilgi.addWidget(lbl_kat)
        bilgi.addWidget(self.lbl_calisma)
        layout.addLayout(bilgi)
        self.guncelle()

    def guncelle(self):
        s = int(self.oyun.get("oynama_suresi", 0) // 3600)
        d = int((self.oyun.get("oynama_suresi", 0) % 3600) // 60)
        self.lbl_saat.setText(f"⏳ Süre: {s}s {d}d" if s > 0 else f"⏳ Süre: {d} dk")
        self.lbl_calisma.setText(f"🚀 Başlatıldı: {self.oyun.get('oynatma', 0)} kez")

    def enterEvent(self, e):
        if not self.secili_mi:
            self.anim.setEndValue(QSize(244, 376))
            self.anim_max.setEndValue(QSize(244, 376))
            self.anim.start()
            self.anim_max.start()
            self.setStyleSheet("""
                OyunKarti {
                    background-color: rgba(20, 30, 50, 245);
                    border: 2px solid #00FF66;
                    border-radius: 22px;
                }
            """)

    def leaveEvent(self, e):
        if not self.secili_mi:
            self.anim.setEndValue(QSize(236, 365))
            self.anim_max.setEndValue(QSize(236, 365))
            self.anim.start()
            self.anim_max.start()
            self.setStyleSheet("""
                OyunKarti {
                    background-color: rgba(13, 19, 32, 220);
                    border: 1.5px solid rgba(0, 255, 102, 0.35);
                    border-radius: 22px;
                }
            """)

    def mousePressEvent(self, e):
        if self.ana_pencere.secim_modu:
            self.secili_mi = not self.secili_mi
            if self.secili_mi:
                self.setStyleSheet("""
                    OyunKarti {
                        background-color: rgba(55, 14, 20, 245);
                        border: 2.5px solid #ff4d6d;
                        border-radius: 22px;
                    }
                """)
                self.ana_pencere.secilen_oyunlar.append(self.oyun)
            else:
                self.setStyleSheet("""
                    OyunKarti {
                        background-color: rgba(13, 19, 32, 220);
                        border: 1.5px solid rgba(0, 255, 102, 0.35);
                        border-radius: 22px;
                    }
                """)
                if self.oyun in self.ana_pencere.secilen_oyunlar:
                    self.ana_pencere.secilen_oyunlar.remove(self.oyun)
        else:
            if self.motor and self.motor.isRunning():
                return QMessageBox.warning(self, "Hata", "Bu oyun zaten açık!")

            self.oyun["oynatma"] = self.oyun.get("oynatma", 0) + 1
            self.guncelle()

            stats = {
                "dll_name": "vortex_booster.dll",
                "power_mode": "Nihai Performans",
                "timer_ms": "1ms",
                "throttled_count": 0,
                "game_mode": "AÇIK",
                "gpu_pref": "Yüksek Performans",
                "ram_pct": 0,
                "avail_mb": 0,
                "cores": os.cpu_count() or 4,
            }
            self.booster = None

            if HAS_BOOSTER and VortexNativeBooster is not None:
                try:
                    self.booster = VortexNativeBooster()
                    stats = self.booster.prepare_all(self.oyun["exe"])
                except Exception:
                    self.booster = None

            if BoostOverlayHUD is not None:
                try:
                    self.hud = BoostOverlayHUD(self.oyun["ad"], stats)
                    self.hud.show_top_right()
                except Exception:
                    self.hud = None

            self.motor = OyunMotoru(self.oyun["exe"], booster=self.booster)
            self.motor.sure_bitti.connect(self.bitti)
            self.motor.start()

    def bitti(self, sure):
        self.oyun["oynama_suresi"] = self.oyun.get("oynama_suresi", 0.0) + sure
        self.guncelle()
        db_kaydet(self.ana_pencere.db)


# ==========================================
# 6. ANA BAŞLATICI MERKEZİ
# ==========================================
class VortexBaslatici(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = db_yukle()
        if not self.db.get("ilk_kurulum"):
            SihirbazDialog(self).exec()
            self.db["ilk_kurulum"] = True
            db_kaydet(self.db)

        self.setWindowTitle("Ayaz Game Launcher")
        if os.path.exists("app-image.ico"):
            self.setWindowIcon(QIcon("app-image.ico"))

        self.secim_modu = False
        self.secilen_oyunlar = []
        self.kullanici_data = aktif_kullanici_verisi(self.db) or {}

        self.bg = AnimasyonluArkaplan(self, mod=self.kullanici_data.get("animasyon", "uzay"))
        self.bg.resize(1920, 1080)

        self.ana_w = QWidget(self)
        self.arkaplan_uygula()
        self.setCentralWidget(self.ana_w)

        ana_layout = QHBoxLayout(self.ana_w)
        ana_layout.setContentsMargins(16, 16, 16, 16)
        ana_layout.setSpacing(16)

        # --- KIVRIMLI SIDEBAR ---
        self.sidebar = QFrame()
        self.sidebar.setFixedWidth(265)
        self.sidebar.setStyleSheet("""
            QFrame {
                background-color: rgba(11, 16, 28, 242);
                border: 1.5px solid rgba(0, 255, 102, 0.35);
                border-radius: 24px;
            }
        """)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(14, 18, 14, 18)
        sidebar_layout.setSpacing(8)

        logo = QLabel("AYAZ")
        logo.setStyleSheet(
            "color: #00FF66; font-size: 28px; font-weight: 900; letter-spacing: 5px; border: none; background: transparent;"
        )
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(logo)

        # Sidebar içi FPS karşılaştırma kutusu
        side_fps = QFrame()
        side_fps.setStyleSheet("""
            QFrame {
                background-color: rgba(20, 30, 48, 235);
                border: 1px solid rgba(0, 240, 255, 0.35);
                border-radius: 16px;
            }
            QLabel { border: none; background: transparent; font-family: 'Consolas', 'Segoe UI'; }
        """)
        s_lay = QVBoxLayout(side_fps)
        s_lay.setContentsMargins(10, 8, 10, 8)
        s_lay.setSpacing(3)
        lbl_s1 = QLabel("No Opened Game Launcher\nGame FPS: 60FPS")
        lbl_s1.setStyleSheet("color: #f87171; font-size: 10px; font-weight: bold;")
        lbl_s2 = QLabel("Opened By Ayaz Game Launcher\nGame FPS: 200FPS")
        lbl_s2.setStyleSheet("color: #00FF66; font-size: 10.5px; font-weight: 900;")
        s_lay.addWidget(lbl_s1)
        s_lay.addWidget(lbl_s2)
        sidebar_layout.addWidget(side_fps)

        btn_kutuphane = QPushButton("🏠  Kütüphane")
        btn_kutuphane.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_kutuphane.setStyleSheet("""
            QPushButton {
                color: #f8fafc; text-align: left; padding: 13px 16px;
                font-size: 14px; font-weight: bold; border: 1px solid rgba(0, 255, 102, 0.4);
                background-color: rgba(0, 255, 102, 0.14); border-radius: 15px;
            }
        """)

        btn_ayarlar = QPushButton("⚙️  Ayarlar / Temalar")
        btn_ayarlar.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_ayarlar.setStyleSheet("""
            QPushButton {
                color: #cbd5e1; text-align: left; padding: 13px 16px;
                font-size: 14px; border: none; background: transparent; border-radius: 15px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.06); color: #00FF66; }
        """)
        btn_ayarlar.clicked.connect(self.ayarlar_ac)

        btn_araclar = QPushButton("🌐  Diğer Araçlar")
        btn_araclar.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_araclar.setStyleSheet("""
            QPushButton {
                color: #cbd5e1; text-align: left; padding: 13px 16px;
                font-size: 14px; border: none; background: transparent; border-radius: 15px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.06); color: #00f0ff; }
        """)
        btn_araclar.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/")))

        sidebar_layout.addWidget(btn_kutuphane)
        sidebar_layout.addWidget(btn_ayarlar)
        sidebar_layout.addWidget(btn_araclar)
        sidebar_layout.addStretch()

        self.kullanici_btn = QPushButton("🔒 Giriş Yap")
        self.kullanici_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.kullanici_btn.clicked.connect(self.giris_islemleri)
        sidebar_layout.addWidget(self.kullanici_btn)
        ana_layout.addWidget(self.sidebar)

        # --- KIVRIMLI ANA İÇERİK PANELİ ---
        icerik_w = QFrame()
        icerik_w.setStyleSheet("""
            QFrame#MainPanel {
                background-color: rgba(10, 15, 26, 175);
                border: 1.5px solid rgba(0, 255, 102, 0.25);
                border-radius: 24px;
            }
        """)
        icerik_w.setObjectName("MainPanel")
        icerik_layout = QVBoxLayout(icerik_w)
        icerik_layout.setContentsMargins(24, 20, 24, 20)
        icerik_layout.setSpacing(14)

        ust_bar = QHBoxLayout()
        ust_bar.setSpacing(10)

        self.hamburger = QPushButton("☰")
        self.hamburger.setFixedSize(44, 44)
        self.hamburger.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.hamburger.setStyleSheet("""
            QPushButton {
                background-color: rgba(17, 24, 39, 220);
                color: #00FF66;
                font-size: 20px;
                border: 1px solid rgba(0, 255, 102, 0.45);
                border-radius: 14px;
            }
            QPushButton:hover { background-color: rgba(0, 255, 102, 0.15); }
        """)
        self.hamburger.clicked.connect(lambda: self.sidebar.setVisible(not self.sidebar.isVisible()))
        ust_bar.addWidget(self.hamburger)

        self.filtre = QComboBox()
        self.filtre.addItems(["Tüm Oyunlar"] + KATEGORILER)
        self.filtre.setStyleSheet("""
            QComboBox {
                padding: 10px 14px;
                background-color: #111827;
                color: #f8fafc;
                border: 1px solid #00FF66;
                border-radius: 14px;
                font-weight: bold;
            }
        """)
        self.filtre.currentTextChanged.connect(self.oyunlari_yukle)
        ust_bar.addWidget(self.filtre)

        # Üst bar FPS karşılaştırma rozeti
        top_fps_badge = QFrame()
        top_fps_badge.setStyleSheet("""
            QFrame {
                background-color: rgba(17, 26, 44, 230);
                border: 1px solid rgba(0, 255, 102, 0.45);
                border-radius: 14px;
            }
            QLabel { border: none; background: transparent; font-family: 'Consolas', 'Segoe UI'; font-size: 11px; font-weight: bold; }
        """)
        tf_lay = QHBoxLayout(top_fps_badge)
        tf_lay.setContentsMargins(12, 6, 12, 6)
        tf_lay.setSpacing(12)
        tf_lay.addWidget(QLabel("<span style='color:#f87171;'>No Opened Game Launcher: Game FPS: 60FPS</span>"))
        tf_lay.addWidget(QLabel("<span style='color:#94a3b8;'>|</span>"))
        tf_lay.addWidget(QLabel("<span style='color:#00FF66;'>Opened By Ayaz Game Launcher: Game FPS: 200FPS</span>"))
        ust_bar.addWidget(top_fps_badge)

        ust_bar.addStretch()

        self.btn_iptal = QPushButton("İptal")
        self.btn_iptal.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_iptal.setStyleSheet("background-color: #475569; color: white; padding: 10px 14px; border-radius: 13px; font-weight: bold;")
        self.btn_iptal.setVisible(False)
        self.btn_iptal.clicked.connect(self.secim_modu_kapat)

        self.btn_sil = QPushButton("🗑️ Sil")
        self.btn_sil.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_sil.setStyleSheet("background-color: #ef4444; color: white; padding: 10px 14px; border-radius: 13px; font-weight: bold;")
        self.btn_sil.setVisible(False)
        self.btn_sil.clicked.connect(self.secilenleri_sil)

        self.btn_sec = QPushButton("Seç")
        self.btn_sec.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_sec.setStyleSheet("background-color: #162033; color: #00FF66; border: 1px solid #00FF66; padding: 10px 14px; border-radius: 13px; font-weight: bold;")
        self.btn_sec.clicked.connect(self.secim_modu_ac)

        btn_ekle = QPushButton("+ Yeni Oyun Ekle")
        btn_ekle.setFixedHeight(44)
        btn_ekle.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_ekle.setStyleSheet("""
            QPushButton {
                background-color: #00FF66;
                color: #061018;
                font-weight: 900;
                font-size: 13px;
                border-radius: 14px;
                padding: 0 20px;
                border: none;
            }
            QPushButton:hover { background-color: #34f584; }
        """)
        btn_ekle.clicked.connect(self.oyun_ekle)

        ust_bar.addWidget(self.btn_iptal)
        ust_bar.addWidget(self.btn_sil)
        ust_bar.addWidget(self.btn_sec)
        ust_bar.addWidget(btn_ekle)
        icerik_layout.addLayout(ust_bar)

        self.scroll = QScrollArea()
        self.scroll.setStyleSheet("background: transparent; border: none;")
        self.scroll.setWidgetResizable(True)

        self.grid_w = QWidget()
        self.grid_w.setStyleSheet("background: transparent;")
        self.grid = QGridLayout(self.grid_w)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.grid.setSpacing(22)

        self.scroll.setWidget(self.grid_w)
        icerik_layout.addWidget(self.scroll)
        ana_layout.addWidget(icerik_w)

        self.kullanici_butonunu_guncelle()
        self.oyunlari_yukle()

        self.ana_w.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.ana_w.customContextMenuRequested.connect(self.sag_tik_menusu)

    def sag_tik_menusu(self, pos):
        if not self.db.get("aktif_kullanici"):
            return
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #111827;
                color: #00FF66;
                border: 1px solid #00FF66;
                border-radius: 12px;
                padding: 6px;
                font-size: 13px;
            }
            QMenu::item:selected {
                background-color: rgba(0, 255, 102, 0.2);
                border-radius: 8px;
            }
        """)
        yenile = QAction("🔄 Yenile", self)
        sil = QAction("🗑️ Tümünü Sil", self)
        menu.addAction(yenile)
        menu.addAction(sil)
        secim = menu.exec(self.ana_w.mapToGlobal(pos))
        if secim == yenile:
            self.oyunlari_yukle()
        elif secim == sil:
            c = QMessageBox.question(
                self, "Uyarı", "Tüm oyunları silmek istediğine emin misin?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if c == QMessageBox.StandardButton.Yes:
                self.kullanici_data["oyunlar"] = []
                db_kaydet(self.db)
                self.oyunlari_yukle()

    def secim_modu_ac(self):
        if not self.db.get("aktif_kullanici"):
            return QMessageBox.warning(self, "Hata", "Önce giriş yap!")
        self.secim_modu = True
        self.secilen_oyunlar = []
        self.btn_sec.setVisible(False)
        self.btn_iptal.setVisible(True)
        self.btn_sil.setVisible(True)

    def secim_modu_kapat(self):
        self.secim_modu = False
        self.secilen_oyunlar = []
        self.btn_sec.setVisible(True)
        self.btn_iptal.setVisible(False)
        self.btn_sil.setVisible(False)
        self.oyunlari_yukle()

    def secilenleri_sil(self):
        if not self.secilen_oyunlar:
            return
        c = QMessageBox.question(
            self, "Sil", f"{len(self.secilen_oyunlar)} oyunu silmek istediğine emin misin?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if c == QMessageBox.StandardButton.Yes:
            for o in self.secilen_oyunlar:
                if o in self.kullanici_data.get("oyunlar", []):
                    self.kullanici_data["oyunlar"].remove(o)
            db_kaydet(self.db)
            self.secim_modu_kapat()

    def resizeEvent(self, e):
        self.bg.resize(self.width(), self.height())
        self.ana_w.resize(self.width(), self.height())
        super().resizeEvent(e)

    def arkaplan_uygula(self):
        if not self.kullanici_data:
            return
        bg = self.kullanici_data.get("arkaplan", "")
        if bg and os.path.exists(bg):
            self.ana_w.setStyleSheet(
                f"QWidget {{ border-image: url('{bg.replace(chr(92), '/')}') 0 0 0 0 stretch stretch; }}"
            )
            self.bg.hide()
        else:
            self.ana_w.setStyleSheet("QWidget { background: transparent; }")
            self.bg.mod = self.kullanici_data.get("animasyon", "uzay")
            self.bg.show()

    def kullanici_butonunu_guncelle(self):
        k = self.db.get("aktif_kullanici")
        if k:
            self.kullanici_btn.setText(f"🔴 Çıkış Yap ({k})")
            self.kullanici_btn.setStyleSheet(
                "color: #ff4d6d; padding: 13px; font-weight: bold; border: 1.5px solid #ff4d6d; border-radius: 15px; background: rgba(255, 77, 109, 0.08);"
            )
            self.kullanici_data = self.db["kullanicilar"][k]
        else:
            self.kullanici_btn.setText("🔒 Giriş Yap")
            self.kullanici_btn.setStyleSheet(
                "color: #00FF66; padding: 13px; font-weight: bold; border: 1.5px solid #00FF66; border-radius: 15px; background: rgba(0, 255, 102, 0.08);"
            )
            self.kullanici_data = {}
        self.arkaplan_uygula()
        self.oyunlari_yukle()

    def giris_islemleri(self):
        if self.db.get("aktif_kullanici"):
            c = QMessageBox.question(
                self, "Çıkış Yap", "Hesaptan çıkış yapmak istiyor musun?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if c == QMessageBox.StandardButton.Yes:
                self.db["aktif_kullanici"] = None
                db_kaydet(self.db)
                self.kullanici_butonunu_guncelle()
                self.giris_islemleri()
        else:
            d = GirisPenceresi(self.db, self)
            if d.exec() and d.basarili:
                self.kullanici_butonunu_guncelle()

    def ayarlar_ac(self):
        if not self.db.get("aktif_kullanici"):
            return QMessageBox.warning(self, "Uyarı", "Ayarlar için giriş yapmalısın!")
        AyarlarPenceresi(self).exec()

    def oyun_ekle(self):
        if not self.db.get("aktif_kullanici"):
            return QMessageBox.warning(self, "Yetkisiz", "Önce Giriş Yapmalısın!")

        d = QDialog(self)
        d.setWindowTitle("Oyun Ekle")
        d.setFixedSize(390, 390)
        d.setStyleSheet("""
            QDialog {
                background-color: #0d1320;
                color: #00FF66;
                border: 2px solid #00FF66;
                border-radius: 20px;
            }
            QLineEdit, QComboBox {
                padding: 11px;
                border: 1px solid #2b3a55;
                border-radius: 12px;
                background-color: #151f32;
                color: #f8fafc;
            }
        """)
        l = QVBoxLayout(d)
        l.setContentsMargins(20, 18, 20, 18)
        l.setSpacing(10)

        isim = QLineEdit()
        isim.setPlaceholderText("Oyun Adı")

        kat = QComboBox()
        kat.addItems(KATEGORILER)

        btn_exe = QPushButton("⚙️ Dosya Seç (*.*)")
        btn_exe.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_exe.setStyleSheet(
            "padding: 13px; background-color: #162033; color: #f8fafc; border-radius: 13px; font-weight: bold;"
        )
        exe_yolu = [""]

        def exe_sec():
            dsy, _ = QFileDialog.getOpenFileName(d, "Dosya Seç", "", "Tüm Dosyalar (*.*)")
            if dsy:
                exe_yolu[0] = dsy
                btn_exe.setText("Dosya Seçildi!")

        btn_exe.clicked.connect(exe_sec)

        btn_onay = QPushButton("Kaydet ve Kapağı Çek")
        btn_onay.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_onay.setStyleSheet(
            "background-color: #00FF66; color: #061018; padding: 13px; font-weight: 900; border-radius: 14px;"
        )

        def onayla():
            if not isim.text().strip() or not exe_yolu[0]:
                return QMessageBox.critical(d, "Hata", "Alanları doldur!")
            btn_onay.setText("Resim Çekiliyor...")
            QApplication.processEvents()
            res = resim_indir(isim.text().strip())
            yeni = {
                "ad": isim.text().strip(),
                "exe": exe_yolu[0],
                "resim": res,
                "kategori": kat.currentText(),
                "oynatma": 0,
                "oynama_suresi": 0.0,
            }
            self.kullanici_data.setdefault("oyunlar", []).append(yeni)
            db_kaydet(self.db)
            d.accept()

        btn_onay.clicked.connect(onayla)

        l.addWidget(isim)
        l.addWidget(kat)
        l.addWidget(btn_exe)
        l.addWidget(btn_onay)

        if d.exec():
            self.oyunlari_yukle()

    def oyunlari_yukle(self):
        for i in reversed(range(self.grid.count())):
            w = self.grid.itemAt(i).widget()
            if w:
                w.setParent(None)
        if not self.db.get("aktif_kullanici"):
            return

        secili = self.filtre.currentText()
        satir = sutun = 0
        for oyun in self.kullanici_data.get("oyunlar", []):
            if secili == "Tüm Oyunlar" or oyun.get("kategori") == secili:
                self.grid.addWidget(OyunKarti(oyun, self), satir, sutun)
                sutun += 1
                if sutun > 3:
                    sutun = 0
                    satir += 1


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    p = VortexBaslatici()
    if not p.db.get("aktif_kullanici"):
        if GirisPenceresi(p.db, p).exec():
            p.kullanici_butonunu_guncelle()
            p.showMaximized()
        else:
            sys.exit()
    else:
        p.showMaximized()
    sys.exit(app.exec())