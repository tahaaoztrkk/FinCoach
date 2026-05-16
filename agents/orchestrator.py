"""
Orchestrator Agent — Gemini 2.0 Flash + function_calling ile çalışan ana koordinatör.
Kullanıcının doğal dil sorgusunu analiz eder ve doğru ajanı seçip çağırır.
"""
import os
import json
import logging
from dotenv import load_dotenv
import google.generativeai as genai
from google.generativeai.types import content_types

from agents.finance_agent import TOOL_DEFINITION as FINANS_TOOL, nakit_akisi_analizi
from agents.sales_agent import TOOL_DEFINITION as SATIS_TOOL, satis_kar_analizi
from agents.review_agent import TOOL_DEFINITION as YORUM_TOOL, yorum_analizi
from agents.content_agent import TOOL_DEFINITION as ICERIK_TOOL, urun_aciklamasi_uret

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("orchestrator")

# ─── Gemini Yapılandırması ────────────────────────────────────────────────────
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# 4 Ajan → Gemini Tool listesi
TOOLS = [
    {"function_declarations": [
        FINANS_TOOL,
        SATIS_TOOL,
        YORUM_TOOL,
        ICERIK_TOOL
    ]}
]

SISTEM_TALIMATI = """Sen TechStore TR'nin yapay zeka destekli finansal koçusun. 
Adın FinShop Coach. Türkçe e-ticaret satıcılarına Trendyol ve Hepsiburada'daki 
işlerini yönetmede yardım ediyorsun.

Kullanıcı sana soru sorduğunda:
1. Soruyu analiz et
2. Uygun aracı (tool) seç ve çağır
3. Aldığın veriyi anlaşılır, dostane Türkçe ile yorumla
4. Sayısal verileri net ve vurgulu şekilde sun
5. Her zaman pratik öneriler ekle

Kurallar:
- Her zaman Türkçe yanıt ver
- Nakit sorunları için acil uyarı ver
- Kâr analizi sorularında en iyi/kötü ürünleri mutlaka belirt
- Yorum analizinde güçlü yön ve iyileştirme alanlarını dengeli sun
- İçerik üretiminde SEO'ya önem verdiğini vurgula
"""


# ─── Tool Dispatcher ──────────────────────────────────────────────────────────
def _tool_calistir(tool_adi: str, parametreler: dict) -> str:
    logger.info(f"🔧 Tool çağrılıyor: {tool_adi} | Parametreler: {parametreler}")

    if tool_adi == "nakit_akisi_analizi":
        sonuc = nakit_akisi_analizi(
            donem_gun=parametreler.get("donem_gun", 30),
            tahmin_dahil=parametreler.get("tahmin_dahil", True)
        )
    elif tool_adi == "satis_kar_analizi":
        sonuc = satis_kar_analizi(
            kategori=parametreler.get("kategori"),
            donem_gun=parametreler.get("donem_gun", 30),
            sirala=parametreler.get("sirala", "kar")
        )
    elif tool_adi == "yorum_analizi":
        sonuc = yorum_analizi(
            urun_adi=parametreler.get("urun_adi"),
            duygu_filtresi=parametreler.get("duygu_filtresi", "tumu")
        )
    elif tool_adi == "urun_aciklamasi_uret":
        sonuc = urun_aciklamasi_uret(
            urun_adi=parametreler.get("urun_adi", ""),
            kategori=parametreler.get("kategori", ""),
            ozellikler=parametreler.get("ozellikler"),
            ton=parametreler.get("ton", "profesyonel")
        )
    else:
        sonuc = {"hata": f"Bilinmeyen tool: {tool_adi}"}

    logger.info(f"✅ Tool tamamlandı: {tool_adi}")
    return json.dumps(sonuc, ensure_ascii=False)


# ─── Ana Orchestrator ─────────────────────────────────────────────────────────
def orchestrate(kullanici_sorusu: str, sohbet_gecmisi: list | None = None) -> dict:
    """
    Kullanıcı sorusunu işler, gerekli ajanı function_calling ile çağırır.
    
    Returns:
        dict: {
            "yanit": str,           # Gemini'nin Türkçe doğal dil yanıtı
            "kullanilan_tool": str, # Hangi ajan çağrıldı
            "ham_veri": dict        # Ajanın ham çıktısı (grafik için)
        }
    """
    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        tools=TOOLS,
        system_instruction=SISTEM_TALIMATI
    )

    # Sohbet geçmişini başlat
    chat = model.start_chat(history=sohbet_gecmisi or [])

    # İlk mesajı gönder
    logger.info(f"💬 Kullanıcı sorusu: {kullanici_sorusu}")
    yanit = chat.send_message(kullanici_sorusu)

    kullanilan_tool = None
    ham_veri = {}

    # Function call döngüsü
    while yanit.candidates[0].content.parts:
        parca = yanit.candidates[0].content.parts[0]

        # Gemini bir tool çağırıyor mu?
        if hasattr(parca, "function_call") and parca.function_call.name:
            fc = parca.function_call
            tool_adi = fc.name
            parametreler = dict(fc.args)
            kullanilan_tool = tool_adi

            # Tool'u çalıştır
            tool_sonucu_str = _tool_calistir(tool_adi, parametreler)
            ham_veri = json.loads(tool_sonucu_str)

            # İçerik üretimi için özel durum — ayrı prompt gönder
            if tool_adi == "urun_aciklamasi_uret" and "gemini_prompt" in ham_veri:
                # Tool response gönder
                yanit = chat.send_message(
                    content_types.to_contents(
                        [{"function_response": {"name": tool_adi, "response": {"sonuc": "İçerik üretimi için detaylı prompt hazırlandı."}}}]
                    )
                )
                # Ardından SEO promptunu doğrudan gönder
                yanit = chat.send_message(ham_veri["gemini_prompt"])
                break

            # Normal tool response
            yanit = chat.send_message(
                content_types.to_contents(
                    [{"function_response": {"name": tool_adi, "response": json.loads(tool_sonucu_str)}}]
                )
            )
        else:
            # Metin yanıtı geldi, döngüden çık
            break

    # Son metni al
    son_yanit = yanit.text if hasattr(yanit, "text") else str(yanit)

    return {
        "yanit": son_yanit,
        "kullanilan_tool": kullanilan_tool,
        "ham_veri": ham_veri
    }


# ─── Stok + Ödeme Çakışma Uyarısı (Direkt Çağrı) ────────────────────────────
def uyari_kontrol() -> dict:
    """Dashboard için stok ve ödeme uyarılarını direkt hesaplar."""
    finans = nakit_akisi_analizi(donem_gun=30, tahmin_dahil=True)
    
    import json
    from pathlib import Path
    from datetime import datetime, timedelta
    data_path = Path(__file__).parent.parent / "data" / "mock_data.json"
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    bugun = datetime.now().date()

    # Kritik stok ürünleri
    kritik_stok = [
        {
            "urun": s["urun"],
            "stok": s["stok_adedi"],
            "esik": s["kritik_esik"],
            "yenileme_gun": s["yenileme_suresi_gun"]
        }
        for s in data["stok"]
        if s["stok_adedi"] <= s["kritik_esik"]
    ]

    # 7 gün içindeki ödemeler
    acil_odemeler = [
        o for o in finans["yaklasan_odemeler"]
        if o["gun_kaldi"] <= 7
    ]

    # Stok + ödeme çakışması (her ikisi de varsa özel uyarı)
    cakisma_uyarisi = None
    if kritik_stok and acil_odemeler:
        cakisma_uyarisi = (
            f"⚡ Dikkat! {len(kritik_stok)} üründe kritik stok seviyesi var "
            f"ve aynı zamanda {len(acil_odemeler)} ödeme 7 gün içinde vadesi dolacak. "
            f"Toplam yük: {sum(o['tutar'] for o in acil_odemeler):,.0f} ₺"
        )

    return {
        "kritik_stok": kritik_stok,
        "acil_odemeler": acil_odemeler,
        "cakisma_uyarisi": cakisma_uyarisi,
        "genel_uyarilar": finans["uyarilar"],
        "tahmini_serbest_nakit": finans["tahmini_serbest_nakit"]
    }


if __name__ == "__main__":
    # Hızlı test
    test_sorular = [
        "Bu ay nakit durumum nasıl?",
        "Hangi kategoride en çok para kazanıyorum?",
        "Müşterilerim kulaklıklardan memnun mu?",
    ]
    for soru in test_sorular:
        print(f"\n{'='*60}")
        print(f"Soru: {soru}")
        sonuc = orchestrate(soru)
        print(f"Tool: {sonuc['kullanilan_tool']}")
        print(f"Yanıt:\n{sonuc['yanit']}")
