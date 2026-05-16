# FinShop Coach 💼

**KOBİ E-Ticaret Finansal Koçu** — BTK Hackathon 2026

Trendyol/Hepsiburada satıcıları için Gemini 2.0 Flash tabanlı çok-ajanlı finansal koçluk sistemi.

## 🚀 Özellikler

| Özellik | Ajan | Açıklama |
|---|---|---|
| 💰 Nakit Akışı | `finance_agent` | Gelir-gider dengesi, ödeme takviми |
| 📊 Kâr Analizi | `sales_agent` | Kategori & ürün bazlı kâr marjı |
| ⭐ Yorum Analizi | `review_agent` | Duygu analizi, şikayet tespiti |
| ✍️ SEO İçerik | `content_agent` | Türkçe ürün açıklaması üretimi |
| 🤖 AI Chat | `orchestrator` | Gemini function_calling koordinatörü |

## 🏗️ Mimari

```
Streamlit UI → FastAPI Backend → Orchestrator (Gemini 2.0 Flash + function_calling)
                                      ├── finance_agent
                                      ├── sales_agent
                                      ├── review_agent
                                      └── content_agent
```

## ⚡ Kurulum

```bash
# 1. Bağımlılıkları kur
pip install -r requirements.txt

# 2. API Key ayarla
cp .env.example .env
# .env dosyasını aç → GEMINI_API_KEY=... ekle

# 3. FastAPI backend başlat (Terminal 1)
cd finshop-coach
python -m uvicorn api.main:app --reload --port 8000

# 4. Streamlit dashboard başlat (Terminal 2)
streamlit run ui/dashboard.py
```

## 📁 Proje Yapısı

```
finshop-coach/
├── agents/
│   ├── orchestrator.py      # Gemini 2.0 Flash + function_calling
│   ├── finance_agent.py     # Nakit akışı analizi
│   ├── sales_agent.py       # Satış & kâr analizi
│   ├── review_agent.py      # Yorum duygu analizi
│   └── content_agent.py     # SEO açıklama üretici
├── api/
│   └── main.py              # FastAPI endpoint'ler
├── data/
│   └── mock_data.json       # Demo verisi
├── ui/
│   └── dashboard.py         # Streamlit arayüzü
├── .env                     # GEMINI_API_KEY
└── requirements.txt
```

## 🔑 Gemini API Key

[Google AI Studio](https://aistudio.google.com/apikey) adresinden ücretsiz API key alabilirsin.

## 📡 API Endpoint'leri

| Endpoint | Metod | Açıklama |
|---|---|---|
| `/api/sohbet` | POST | Orchestrator — doğal dil soru |
| `/api/nakit-akisi` | POST | Nakit akışı analizi |
| `/api/satis-analizi` | POST | Satış & kâr analizi |
| `/api/yorum-analizi` | POST | Yorum duygu analizi |
| `/api/icerik-uret` | POST | SEO içerik üretimi |
| `/api/uyarilar` | GET | Stok + ödeme uyarıları |
| `/api/dashboard-ozet` | GET | Dashboard özet verisi |

## 🏆 Hackathon — Değerlendirme Kriterleri

- ✅ **Kullanıcı Değeri** — Gerçek KOBİ sorunlarına çözüm
- ✅ **Teknik** — FastAPI + Gemini function_calling + multi-agent
- ✅ **Agentic Yapı** — 4 ajan + Orchestrator, function_calling ile koordinasyon
- ✅ **Yenilik** — Türk e-ticaret pazarına özel finansal koçluk
- ✅ **Kullanıcı Dostu** — Streamlit dashboard + AI Chat
# FinCoach
