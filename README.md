# DXF CAD Pro v5.0

 Python ile yazılmış 2D CAD uygulaması.

## Özellikler

### Çizim Nesneleri (14 tip)
- **Temel:** Çizgi, Dikdörtgen, Daire (3 farklı yöntem), Yay (3 farklı), Elips
- **İleri:** Polyline, Spline (Catmull-Rom), Çokgen
- **Yardımcı:** Nokta, Sonsuz Çizgi (XLine), Işın (Ray), Tarama (Hatch)
- **Metin:** Tek satır, çok satır (MText)
- **Boyutlandırma:** Doğrusal, Eğik, Açı, Yarıçap, Çap

### Object Snap (OSNAP) — 8 tip
- Endpoint (uç nokta)
- Midpoint (orta nokta)
- Center (merkez)
- Quadrant (çeyrek)
- Intersection (kesişim)
- Perpendicular (dik)
- Tangent (teğet)
- Nearest (en yakın)

İmleç yakındaki noktalara yapışır, görsel işaretçilerle gösterilir (yeşil).

### Düzenleme Komutları
- **Move** (Taşı), **Copy** (Kopyala), **Rotate** (Döndür), **Scale** (Ölçekle), **Mirror** (Aynala)
- **Offset** — paralel kopya
- **Trim** — kesip atma, **Extend** — uzatma
- **Fillet** — yuvarlatılmış köşe (yarıçaplı)
- **Chamfer** — eğik köşe
- **Array** — dikdörtgensel ve polar kopyalama
- **Explode** — bileşik nesneyi parçala
- **Stretch** — esneme, **Join** — birleştirme

### Katman Yönetimi
-  katman özellikleri:
  - Görünürlük (On/Off)
  - Donma (Freeze) — tamamen göz ardı et
  - Kilit (Lock) — düzenlemeyi engelle
  - Yazdırılabilirlik (Plot)
  - Renk
  - **Linetype** (Çizgi tipi) — Continuous, Dashed, Dotted, DashDot, Center, Hidden, Phantom, Border
  - **Lineweight** (Çizgi kalınlığı) — mm cinsinden
  - Saydamlık

### Komut Satırı
 koordinat girişi:
- `10,20` → Mutlak koordinat
- `@5,3` → Göreceli koordinat
- `@100<45` → Polar göreceli (uzaklık < açı)
- `100<30` → Polar mutlak

Komut takma adları: `LINE` / `L`, `CIRCLE` / `C`, `RECT` / `R`, `ARC` / `A`, `MOVE` / `M`, `OFFSET` / `O`, vs.

### Properties Palette
- Çoklu seçim destekli
- Ortak özellikler düzenlenebilir, farklı olanlar `*Çeşitli*` olarak gösterilir
- Geometri (tek seçim) ve ölçü bilgileri (uzunluk, alan, çevre, yay uzunluğu)

### Modlar
- **Grid** (F7), **Snap** (F9), **Ortho** (F8), **Polar** (F10), **OSNAP** (F3)
- Status bar'dan tıklanabilir toggle'lar

### DXF I/O
- Tüm temel DXF entity tiplerini içe ve dışa aktarım
- ezdxf kütüphanesi ile uyumlu

### Belge Formatı
- `.dcad` — JSON tabanlı yerli format (versiyon 2.0)
- Son kullanılanlar listesi otomatik tutulur
- Tüm ayarlar (grid, snap, modlar) belgeyle birlikte kaydedilir

## Kurulum

```bash
pip install -r requirements.txt
```

Gerekli kütüphaneler:
- PyQt6 ≥ 6.5
- ezdxf ≥ 1.0
- shapely ≥ 2.0
- numpy ≥ 1.24

## Çalıştırma

```bash
python main.py
```

## Klasör Yapısı

```
dxf_cad_pro/
├── main.py                 # Giriş noktası
├── requirements.txt
├── examples/               # Örnek DXF dosyaları
└── app/
    ├── models/             # Veri modelleri
    │   ├── entities.py     # 14+ entity tipi
    │   ├── layer.py
    │   ├── linetype.py
    │   ├── block.py
    │   └── document.py
    ├── core/               # İş mantığı
    │   ├── geometry.py     # Vektör, kesişim, dönüşüm
    │   ├── modify.py       # Move, Copy, Rotate, Trim, Fillet, ...
    │   ├── osnap.py        # Object snap motoru
    │   ├── coordinate.py   # koordinat parser
    │   ├── commands.py     # Undo/redo
    │   ├── dxf_io.py       # DXF içe/dışa aktarım
    │   └── document_io.py  # .dcad
    └── ui/                 # Arayüz
        ├── theme.py        #  CAD teması
        ├── canvas.py       # Çizim yüzeyi (~1700 satır)
        ├── command_line.py
        ├── welcome.py      # Karşılama ekranı
        ├── main_window.py  # Ana pencere — entegrasyon
        ├── panels/         # Tools, Layers, Properties
        └── dialogs/
```

## Klavye Kısayolları

### Dosya
| Kısayol | İşlem |
|---|---|
| Ctrl+N | Yeni proje |
| Ctrl+O | Aç |
| Ctrl+S | Kaydet |
| Ctrl+Shift+S | Farklı kaydet |
| Ctrl+I | DXF içe aktar |
| Ctrl+E | DXF dışa aktar |

### Düzenleme
| Kısayol | İşlem |
|---|---|
| Ctrl+Z | Geri al |
| Ctrl+Y | İleri al |
| Delete | Sil |
| Ctrl+A | Tümünü seç |
| Esc | Aktif aracı/seçimi iptal et |

### Çizim Araçları
| Tuş | Araç |
|---|---|
| S | Seç |
| L | Çizgi |
| R | Dikdörtgen |
| C | Daire |
| A | Yay (3 nokta) |
| P | Polyline |
| E | Elips |
| K | Spline |
| T | Metin |
| H | Tarama |
| G | Çokgen |
| X | Sonsuz çizgi |

### Düzenleme Komutları
| Tuş | İşlem |
|---|---|
| M | Taşı |
| O | Offset |
| F | Fillet (yuvarla) |

### Boyutlandırma
| Kısayol | İşlem |
|---|---|
| D | Doğrusal |
| Shift+D | Eğik |
| Shift+A | Açı |
| Ctrl+D | Yarıçap |
| Ctrl+Shift+D | Çap |

### Görünüm
| Kısayol | İşlem |
|---|---|
| F2 | Tümünü göster |
| Ctrl+= / Ctrl+- | Yakınlaştır / Uzaklaştır |
| Ctrl+0 | Zoom sıfırla |
| Space (basılı) | Pan |
| F7 | Izgara aç/kapa |
| F9 | Snap aç/kapa |
| F8 | Ortho aç/kapa |
| F10 | Polar aç/kapa |
| F3 | OSNAP aç/kapa |

### Diğer
| Kısayol | İşlem |
|---|---|
| F11 | Komut satırına odaklan |
| Ctrl+1 | Özellikler paneli |
| Ctrl+2 | Katmanlar paneli |
| F1 | Yardım |

## Çizim Akışları

### Çizgi
1. Aracı seç (`L`)
2. Başlangıç noktasını tıkla
3. Bitiş noktasını tıkla
4. Sürekli çizim — bir sonraki çizgi son noktadan başlar
5. Esc ile bitir

### Daire (Merkez + Yarıçap)
1. `C` veya araç paneli → Daire
2. Merkez noktasını tıkla
3. Yarıçap noktasını tıkla — anında oluşur

### Polyline
1. `P` veya Polyline aracı
2. Sırayla noktaları tıkla
3. **Enter** veya **çift tık** ile bitir

### Move (Taşı)
1. Önce nesneleri seç
2. `M` tuşuna bas
3. Taban (referans) noktayı tıkla
4. Hedef noktayı tıkla — taşıma uygulanır

### Fillet (Yuvarla)
1. `F` tuşuna bas
2. Yarıçap iste — gir
3. İlk doğruyu tıkla
4. İkinci doğruyu tıkla
5. Köşe yuvarlatılır

## Mimari Notlar

### Entity Tasarımı
Her entity sınıfı şu metodları implement eder:
- `bbox()` — sınırlayıcı kutu
- `translate(dx, dy)`, `rotate(center, angle)`, `scale_by(center, factor)`, `mirror(p1, p2)`
- `hit_test(x, y, tol)` — fare ile yakalama
- `snap_points()` — OSNAP için referans noktalar
- `clone()`, `to_dict()`, `from_dict()`

### Komut Sistemi
Tüm değişiklikler `Command` nesneleriyle yapılır → undo/redo otomatik çalışır.

`CommandHistory` 200 adımlık geçmiş tutar, listener'lar bilgilendirilir.

### Canvas
Yaklaşık 1700 satırlık tek dosya. Tool dispatch için state machine pattern kullanır.
Her aracın kendi step sırası vardır (örn: 3 nokta dairesi 3 ayrı tıklama bekler).

## Lisans

PyQt6 (GPL/Commercial), ezdxf (MIT), shapely (BSD), numpy (BSD).
Bu kod açık kaynak bileşenleri kullanır.

---

**Versiyon:** 5.0
**Geliştirme:** Python 3.10+ / PyQt6
