# Kim, Neyi, Neden Dedi?

`tyt-tarih-uygulamasi`, TYT (Temel Yeterlilik Testi) tarih hazırlığına yönelik hazırlanmış, yorum-temelli quiz oyunudur.

Projede iki istemci vardır:
- **Web istemcisi**: `index.html`, `app.js`, `styles.css`, `mobile.html`, `mobile.css`
- **Masaüstü istemcisi**: `main.py`, `ui.py`, `game_state.py`, `scoring.py`

Soru bankası iki istemci tarafından ortak kullanılır: `question_bank.py` ve `data/`.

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
├── index.html
├── mobile.html
├── app.js
├── styles.css
├── mobile.css
├── main.py
├── ui.py
├── game_state.py
├── scoring.py
├── settings.py
├── question_bank.py
├── data/
│   └── questions.json
├── assets/
│   └── icon.png
├── progress.json
└── README.md
```

- **Web istemcisi**: `index.html`, `app.js`, `styles.css`, `mobile.html`, `mobile.css`
- **Masaüstü istemcisi**: `main.py`, `ui.py`, `game_state.py`, `scoring.py`
- **Ortak soru bankası**: `question_bank.py`, `data/questions.json`

## Kurulum

### Web istemcisi

Ek paket kurulumu gerekmez. Yerel sunucu için Python yeterlidir:

```bash
python3 -m http.server 8000
```

### Masaüstü istemcisi

Masaüstü sürüm için Pygame kurulmalıdır:

```bash
python3 -m pip install pygame
```

## Çalıştırma

### 1) Web istemcisi (tarayıcı)

Tarayıcıdan doğrudan `index.html` açmak yerine bir yerel sunucu ile çalıştır:

```bash
python3 -m http.server 8000
```

Sonra tarayıcıda aç:

```text
http://localhost:8000
```

### 2) Mobil web istemcisi (telefon)

Aynı sunucu açıkken telefondan aç:

- Aynı Wi-Fi ağında, bilgisayarının yerel IP adresi ile:
  - `http://BILGISAYAR_IP:8000/mobile.html`
- Aynı cihazda test için:
  - `http://localhost:8000/mobile.html`

### 3) Masaüstü istemcisi (Pygame)

```bash
python3 main.py
```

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
