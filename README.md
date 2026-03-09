# Kim, Neyi, Neden Dedi?

TYT/YKS Tarih öğrencileri için hazırlanmış, yorum-temelli quiz oyunu.

Projede iki sürüm vardır:
- **Masaüstü sürüm**: Python + Pygame
- **Web sürüm**: HTML + CSS + JavaScript (tarayıcıdan oynanabilir)

## Özellikler

- Türkçe arayüz, 1920x1080 taban yerleşim
- 3 oyun modu:
  - **Klasik Test**: varsayılan 10 soru, soru süresi ayarlanabilir
  - **Hızlı Tur**: 60 saniyede olabildiğince çok soru
  - **Kart Eşleştirme (Karma)**: çalışma kartı + 16 kart eşleştirme + 60 sn açık kart önizleme
- Puanlama:
  - Doğru: +10
  - Yanlış: -3
  - Süre dolumu: 0
  - 3 doğru seri bonusu: +10
- 150 özgün TYT tarzı tarih sorusu
- Ayarlar:
  - Genel ayarlar bölümü
  - Oyun modu ayarları bölümü
  - Ses açık/kapalı
  - Tam ekran/pencere
  - Süre açık/kapalı
  - Zorluk filtresi (tümü/kolay/orta/zor)
  - Klasik mod soru sayısı
  - Klasik mod soru süresi (5-30 sn)
- Tur sonu raporu:
  - Doğru/yanlış/süre aşımı
  - Soru analizi açıklamaları
  - En çok yanlış yapılan kavramlar
  - Kategori performansı
- Yerel ilerleme kaydı: `progress.json`

## Proje Yapısı

```text
.
├── main.py
├── settings.py
├── game_state.py
├── scoring.py
├── ui.py
├── question_bank.py
├── data/
│   └── questions.json
├── assets/
│   └── icon.png
├── index.html
├── mobile.html
├── app.js
├── styles.css
├── mobile.css
├── progress.json
└── README.md
```

## Kurulum

```bash
python3 -m pip install pygame
```

## Çalıştırma

### 1) Masaüstü sürüm (Pygame)

```bash
python3 main.py
```

### 2) Web sürüm (tarayıcı)

Tarayıcıdan doğrudan `index.html` açmak yerine bir yerel sunucu ile çalıştır:

```bash
cd /Users/talatkarasakal/Documents/tyt-tarih
python3 -m http.server 8000
```

Sonra tarayıcıda aç:

```text
http://localhost:8000
```

### 3) Mobil web sürüm (telefon)

Aynı sunucu açıkken telefondan aç:

- Aynı Wi-Fi ağında, bilgisayarının yerel IP adresi ile:
  - `http://BILGISAYAR_IP:8000/mobile.html`
- Aynı cihazda test için:
  - `http://localhost:8000/mobile.html`

## Doğrulama

```bash
PYTHONPYCACHEPREFIX=/tmp/pycache python3 -m py_compile main.py settings.py game_state.py scoring.py ui.py question_bank.py
python3 - <<'PY'
from question_bank import load_questions, validate_distribution
qs = load_questions()
print(validate_distribution(qs))
print('Toplam kategori:', len(set(q.category for q in qs)))
PY
```

## İçerik Düzenleme

Soru bankası `data/questions.json` içinde tutulur. Her kayıt şu alanları içerir:

- `id`
- `category`
- `concept_or_stem`
- `correct_answer`
- `wrong_answers` (3 seçenek)
- `short_explanation`
- `difficulty` (`easy`, `medium`, `hard`)
- `tags`

Yeni soru eklerken `id` tekrar etmemeli ve `wrong_answers` alanı tam 3 seçenek içermelidir.
