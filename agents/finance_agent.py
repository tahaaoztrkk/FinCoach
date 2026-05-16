"""
Finans Ajanı — Nakit akışı analizi ve ödeme uyarıları.
Gemini function_calling tool olarak tanımlanır.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

DATA_PATH = Path(__file__).parent.parent / "data" / "mock_data.json"


def _load_data() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Gemini Tool Şeması ────────────────────────────────────────────────────────
TOOL_DEFINITION = {
    "name": "nakit_akisi_analizi",
    "description": (
        "Satıcının belirtilen dönem için gelir-gider dengesini analiz eder. "
        "Önümüzdeki günlerin nakit akışı tahminini, kritik ödeme tarihlerini ve "
        "nakit sıkışıklığı uyarılarını üretir."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "donem_gun": {
                "type": "integer",
                "description": "Kaç günlük geçmiş veriyi analiz etmeli (örn: 7, 15, 30)"
            },
            "tahmin_dahil": {
                "type": "boolean",
                "description": "Önümüzdeki 30 günlük nakit tahminini de hesapla"
            }
        },
        "required": ["donem_gun"]
    }
}


# ─── Çekirdek Mantık ───────────────────────────────────────────────────────────
def nakit_akisi_analizi(donem_gun: int = 30, tahmin_dahil: bool = True) -> dict:
    data = _load_data()
    # Demo için: veri setindeki en son sipariş tarihini "bugün" say
    tum_tarihler = [datetime.strptime(s["tarih"], "%Y-%m-%d").date() for s in data["siparisler"]]
    bugun = max(tum_tarihler)
    baslangic = bugun - timedelta(days=donem_gun)

    # Dönem geliri hesapla
    toplam_gelir = 0.0
    toplam_maliyet = 0.0
    gunluk_gelir: dict[str, float] = {}

    for siparis in data["siparisler"]:
        tarih = datetime.strptime(siparis["tarih"], "%Y-%m-%d").date()
        if baslangic <= tarih <= bugun:
            gelir = siparis["adet"] * siparis["birim_fiyat"]
            maliyet = siparis["adet"] * siparis["birim_maliyet"]
            toplam_gelir += gelir
            toplam_maliyet += maliyet
            tarih_str = siparis["tarih"]
            gunluk_gelir[tarih_str] = gunluk_gelir.get(tarih_str, 0) + gelir

    # Yaklaşan ödemeler
    yaklasan_odemeler = []
    toplam_borclanma = 0.0
    for odeme in data["odemeler"]:
        vade = datetime.strptime(odeme["vade_tarihi"], "%Y-%m-%d").date()
        gun_kaldi = (vade - bugun).days
        if 0 <= gun_kaldi <= 30:
            yaklasan_odemeler.append({
                "tur": odeme["tur"],
                "tutar": odeme["tutar"],
                "vade_tarihi": odeme["vade_tarihi"],
                "gun_kaldi": gun_kaldi,
                "oncelik": odeme["oncelik"]
            })
            toplam_borclanma += odeme["tutar"]

    yaklasan_odemeler.sort(key=lambda x: x["gun_kaldi"])

    # Net durum
    net_kar = toplam_gelir - toplam_maliyet
    platform_komisyon_tahmini = toplam_gelir * 0.12  # ~%12 komisyon
    serbest_nakit = net_kar - platform_komisyon_tahmini - toplam_borclanma

    # Uyarı üret
    uyarilar = []
    if serbest_nakit < 0:
        uyarilar.append({
            "seviye": "KRİTİK",
            "mesaj": f"Önümüzdeki 30 günde tahmini {abs(serbest_nakit):,.0f} ₺ nakit açığı bekleniyor!"
        })
    elif serbest_nakit < 5000:
        uyarilar.append({
            "seviye": "UYARI",
            "mesaj": f"Serbest nakit düşük: {serbest_nakit:,.0f} ₺. Harcamaları gözden geçir."
        })

    kritik_odemeler = [o for o in yaklasan_odemeler if o["gun_kaldi"] <= 7]
    if kritik_odemeler:
        uyarilar.append({
            "seviye": "UYARI",
            "mesaj": f"{len(kritik_odemeler)} ödeme 7 gün içinde vadesi dolacak. Toplam: {sum(o['tutar'] for o in kritik_odemeler):,.0f} ₺"
        })

    sonuc = {
        "donem": f"Son {donem_gun} gün",
        "toplam_gelir": round(toplam_gelir, 2),
        "toplam_maliyet": round(toplam_maliyet, 2),
        "brut_kar": round(net_kar, 2),
        "platform_komisyon_tahmini": round(platform_komisyon_tahmini, 2),
        "yaklasan_odemeler_toplam": round(toplam_borclanma, 2),
        "tahmini_serbest_nakit": round(serbest_nakit, 2),
        "yaklasan_odemeler": yaklasan_odemeler,
        "uyarilar": uyarilar,
        "gunluk_gelir_grafik": [
            {"tarih": t, "gelir": round(g, 2)} for t, g in sorted(gunluk_gelir.items())
        ]
    }

    return sonuc
