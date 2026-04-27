<div align="center">

# ◈ GitHub AI Repo Manager

**`Repo Açıklaması Otomasyonu · Python · OpenAI / Claude / Gemini / DeepSeek`**

<br>

[![Live Demo](https://img.shields.io/badge/🌐_Canlı_Demo-GitHub_Pages-1f6feb?style=for-the-badge)](https://eren-oztk.github.io/github-ai-manager)
[![Language](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python)](https://github.com/Eren-Oztk/github-ai-manager)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows)](https://github.com/Eren-Oztk/github-ai-manager)
[![License](https://img.shields.io/badge/Lisans-MIT-green?style=for-the-badge)](LICENSE)

</div>

---

**v1.0.0**

GitHub repolarının açıklama ve etiketlerini yapay zeka ile otomatik olarak oluştur, düzenle ve kaydet.
*Automatically generate and update GitHub repository descriptions and topics using AI.*

---

## Ne Yapar?

GitHub hesabındaki tüm repoları listeler. Seçtiğin bir repoya — ya da tüm repolarına birden — AI ile açıklama ve topic üretip doğrudan GitHub'a kaydeder. OpenAI, Claude, Gemini ve DeepSeek arasında tek tıkla geçiş yapabilirsin.

## Nasıl Çalışır?

1. GitHub API'si üzerinden repo listesi ve README içerikleri çekilir
2. README'nin ilk 2000 karakteri seçilen AI sağlayıcısına gönderilir
3. AI; description (seçilen dilde 1-2 cümle) ve topics (5-7 İngilizce etiket) döner
4. Önizleme gösterilir, onaylanınca `PATCH /repos/{owner}/{repo}` ile GitHub'a yazılır

---

## Özellikler

| Özellik | Açıklama |
|---|---|
| 🤖 Çoklu AI Desteği | OpenAI, Claude, Gemini, DeepSeek — tek arayüzden |
| ⚡ Toplu Güncelleme | Tüm repoları AI ile güncelleyip GitHub'a kaydet |
| 🔍 Değişiklik Önizleme | Eski/yeni farkı kaydetmeden önce göster |
| 🌍 9 Dil | TR, EN, DE, ES, FR, RU, PT, JA, ZH |
| 🔎 Anlık Arama | Yüzlerce repo arasında anlık filtreleme |
| 💾 Ayar Hafızası | Token, API key ve tercihler config.json'a kaydedilir |
| 🛡️ Rate Limit Koruması | Toplu güncellemede API limitine takılmamak için 0.8s gecikme |

---

## Kurulum

### Seçenek A — Tek Tıkla (önerilen)

`run.bat` dosyasını çalıştır. Python yüklüyse kütüphaneleri otomatik kurar ve başlatır.

> Python yüklü değilse: [python.org/downloads](https://www.python.org/downloads) — kurulumda **"Add Python to PATH"** seçeneğini işaretle.

### Seçenek B — Manuel

```bash
pip install customtkinter PyGithub requests
python github_info.py
```

---

## Kullanım

1. ⚙ butonuna tıkla → GitHub kullanıcı adı ve token gir
2. AI sağlayıcısı, modeli ve API Key'i seç
3. Çıktı dilini seç → **Kaydet**
4. Sidebar'dan **Getir** → repo listesi yüklenir
5. Listeden bir repo seç
6. **🤖 AI ile Doldur** → önizlemeyi incele → **💾 GitHub'a Kaydet**
   — ya da —
   **⚡ Toplu Güncelle** ile tüm repoları tek seferde işle

---

## API Anahtarları

| Sağlayıcı | Nereden |
|---|---|
| GitHub Token | [github.com/settings/tokens](https://github.com/settings/tokens) → `repo` scope |
| OpenAI | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| Anthropic Claude | [console.anthropic.com](https://console.anthropic.com) |
| Google Gemini | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) |
| DeepSeek | [platform.deepseek.com](https://platform.deepseek.com) |

---

## Bağımlılıklar

| Kütüphane | Versiyon | Açıklama |
|---|---|---|
| customtkinter | 5.2.2 | Modern tkinter UI framework |
| PyGithub | 2.9.1 | GitHub REST API istemcisi |
| requests | 2.33.1 | HTTP istekleri |

---

## Güvenlik Notu

`config.json` dosyasına GitHub token ve AI API key kaydedilir. Bu dosya `.gitignore`'dadır — **kesinlikle commit etme.**
Şablon için `config.example.json` dosyasını kullan.

---

## Bilinen Limitasyonlar

- GitHub API: saatte 5000 istek limiti (token ile)
- Toplu güncelleme sırasında internet bağlantısı kesilirse kaldığı yerden devam etmez
- macOS/Linux'ta `.bat` çalışmaz — `python github_info.py` komutunu kullan

---

## Lisans

MIT © [Eren-Oztk](https://github.com/Eren-Oztk)
