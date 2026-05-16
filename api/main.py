"""
FastAPI Backend — FinShop Coach REST API
Tüm ajan çağrılarını HTTP endpoint'lerine expose eder.
"""
import os
import sys
from pathlib import Path

# Proje kökünü Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from agents.orchestrator import orchestrate, uyari_kontrol
from agents.finance_agent import nakit_akisi_analizi
from agents.sales_agent import satis_kar_analizi
from agents.review_agent import yorum_analizi
from agents.content_agent import urun_aciklamasi_uret

load_dotenv()

app = FastAPI(
    title="FinShop Coach API",
    description="KOBİ E-Ticaret Finansal Koçu — Gemini 2.0 Flash tabanlı çok-ajanlı sistem",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Request Modelleri ────────────────────────────────────────────────────────
class ChatIstegi(BaseModel):
    soru: str
    gecmis: list | None = None


class NakitAkisiIstegi(BaseModel):
    donem_gun: int = 30
    tahmin_dahil: bool = True


class SatisIstegi(BaseModel):
    kategori: str | None = None
    donem_gun: int = 30
    sirala: str = "kar"


class YorumIstegi(BaseModel):
    urun_adi: str | None = None
    duygu_filtresi: str = "tumu"


class IcerikIstegi(BaseModel):
    urun_adi: str
    kategori: str
    ozellikler: list[str] | None = None
    ton: str = "profesyonel"


# ─── Endpoint'ler ─────────────────────────────────────────────────────────────

@app.get("/")
def kok():
    return {"mesaj": "FinShop Coach API çalışıyor 🚀", "versiyon": "1.0.0"}


@app.get("/api/saglik")
def saglik():
    gemini_key = bool(os.getenv("GEMINI_API_KEY"))
    return {
        "durum": "aktif",
        "gemini_api": "bağlı" if gemini_key else "API KEY YOK",
        "model": "gemini-2.0-flash"
    }


@app.post("/api/sohbet")
async def sohbet(istek: ChatIstegi):
    """
    Ana orchestrator endpoint'i.
    Kullanıcı sorusunu Gemini 2.0 Flash + function_calling ile işler.
    Hangi ajanın çağrıldığını ve ham veriyi de döner.
    """
    try:
        sonuc = orchestrate(istek.soru, istek.gecmis)
        return {
            "yanit": sonuc["yanit"],
            "kullanilan_ajan": sonuc["kullanilan_tool"],
            "ham_veri": sonuc["ham_veri"],
            "basarili": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Orchestrator hatası: {str(e)}")


@app.post("/api/nakit-akisi")
async def nakit_akisi(istek: NakitAkisiIstegi):
    """Nakit akışı analizi — finance_agent doğrudan çağrısı."""
    try:
        return nakit_akisi_analizi(
            donem_gun=istek.donem_gun,
            tahmin_dahil=istek.tahmin_dahil
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/satis-analizi")
async def satis_analizi(istek: SatisIstegi):
    """Satış ve kâr analizi — sales_agent doğrudan çağrısı."""
    try:
        return satis_kar_analizi(
            kategori=istek.kategori,
            donem_gun=istek.donem_gun,
            sirala=istek.sirala
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/yorum-analizi")
async def yorum(istek: YorumIstegi):
    """Yorum duygu analizi — review_agent doğrudan çağrısı."""
    try:
        return yorum_analizi(
            urun_adi=istek.urun_adi,
            duygu_filtresi=istek.duygu_filtresi
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/icerik-uret")
async def icerik_uret(istek: IcerikIstegi):
    """
    SEO içerik üretimi — content_agent + Gemini doğrudan çağrısı.
    Orchestrator'ı kullanarak Gemini'nin tam SEO metnini üretmesini sağlar.
    """
    try:
        soru = (
            f"Şu ürün için SEO uyumlu bir Trendyol/Hepsiburada ürün açıklaması yaz: "
            f"'{istek.urun_adi}', kategori: {istek.kategori}. "
            f"Ton: {istek.ton}."
        )
        if istek.ozellikler:
            soru += f" Özellikler: {', '.join(istek.ozellikler)}."
        
        sonuc = orchestrate(soru)
        return {
            "urun_adi": istek.urun_adi,
            "icerik": sonuc["yanit"],
            "basarili": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/uyarilar")
async def uyarilar():
    """
    Stok + ödeme çakışma uyarıları.
    Dashboard'un otomatik yenilediği endpoint.
    """
    try:
        return uyari_kontrol()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard-ozet")
async def dashboard_ozet():
    """Dashboard genel bakış kartları için özet veri."""
    try:
        finans = nakit_akisi_analizi(donem_gun=30)
        satis = satis_kar_analizi(donem_gun=30)
        yorum = yorum_analizi()
        uyari = uyari_kontrol()

        return {
            "toplam_ciro": finans["toplam_gelir"],
            "toplam_kar": finans["brut_kar"],
            "kar_marji": satis["ortalama_kar_marji"],
            "memnuniyet_skoru": yorum["memnuniyet_skoru"],
            "kritik_stok_sayisi": len(uyari["kritik_stok"]),
            "acil_odeme_sayisi": len(uyari["acil_odemeler"]),
            "tahmini_serbest_nakit": finans["tahmini_serbest_nakit"],
            "en_iyi_urun": satis["en_iyi_urun"]["urun"] if satis["en_iyi_urun"] else None,
            "cakisma_uyarisi": uyari["cakisma_uyarisi"],
            "gunluk_gelir": finans["gunluk_gelir_grafik"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
