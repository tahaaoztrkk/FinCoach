"""
Satış Ajanı — Kategori bazlı kâr analizi ve trend tespiti.
Gemini function_calling tool olarak tanımlanır.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

DATA_PATH = Path(__file__).parent.parent / "data" / "mock_data.json"


def _load_data() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Gemini Tool Şeması ────────────────────────────────────────────────────────
TOOL_DEFINITION = {
    "name": "satis_kar_analizi",
    "description": (
        "Ürün ve kategori bazında satış trendlerini, kâr marjlarını ve "
        "platform performansını analiz eder. En çok ve en az kazandıran ürünleri listeler."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "kategori": {
                "type": "string",
                "description": "Belirli bir kategoriyi filtrele (örn: 'Elektronik'). Boş bırakılırsa tüm kategoriler."
            },
            "donem_gun": {
                "type": "integer",
                "description": "Kaç günlük veri analiz edilsin (varsayılan: 30)"
            },
            "sirala": {
                "type": "string",
                "enum": ["kar", "ciro", "adet"],
                "description": "Sıralama kriteri: kar, ciro veya adet"
            }
        },
        "required": []
    }
}


# ─── Çekirdek Mantık ───────────────────────────────────────────────────────────
def satis_kar_analizi(
    kategori: str | None = None,
    donem_gun: int = 30,
    sirala: str = "kar"
) -> dict:
    data = _load_data()
    # Demo için: veri setindeki en son sipariş tarihini "bugün" say
    tum_tarihler = [datetime.strptime(s["tarih"], "%Y-%m-%d").date() for s in data["siparisler"]]
    bugun = max(tum_tarihler)
    baslangic = bugun - timedelta(days=donem_gun)

    # Ürün ve kategori bazlı toplama
    urun_stats: dict[str, dict] = defaultdict(lambda: {
        "urun": "", "kategori": "", "toplam_ciro": 0.0,
        "toplam_maliyet": 0.0, "toplam_adet": 0, "kar": 0.0, "kar_marji": 0.0,
        "platform_trendyol": 0, "platform_hepsiburada": 0
    })

    kategori_stats: dict[str, dict] = defaultdict(lambda: {
        "ciro": 0.0, "maliyet": 0.0, "adet": 0, "kar": 0.0
    })

    toplam_ciro = 0.0
    toplam_kar = 0.0
    platform_stats = {"Trendyol": 0.0, "Hepsiburada": 0.0}

    for siparis in data["siparisler"]:
        tarih = datetime.strptime(siparis["tarih"], "%Y-%m-%d").date()
        if tarih < baslangic:
            continue
        if kategori and siparis["kategori"] != kategori:
            continue

        ciro = siparis["adet"] * siparis["birim_fiyat"]
        maliyet = siparis["adet"] * siparis["birim_maliyet"]
        kar = ciro - maliyet
        ad = siparis["urun"]
        kat = siparis["kategori"]

        urun_stats[ad]["urun"] = ad
        urun_stats[ad]["kategori"] = kat
        urun_stats[ad]["toplam_ciro"] += ciro
        urun_stats[ad]["toplam_maliyet"] += maliyet
        urun_stats[ad]["toplam_adet"] += siparis["adet"]
        urun_stats[ad]["kar"] += kar

        plat = siparis["platform"]
        if "Trendyol" in plat:
            urun_stats[ad]["platform_trendyol"] += siparis["adet"]
        else:
            urun_stats[ad]["platform_hepsiburada"] += siparis["adet"]

        kategori_stats[kat]["ciro"] += ciro
        kategori_stats[kat]["maliyet"] += maliyet
        kategori_stats[kat]["adet"] += siparis["adet"]
        kategori_stats[kat]["kar"] += kar

        toplam_ciro += ciro
        toplam_kar += kar
        platform_stats.get(plat.split(" ")[0], None)
        if "Trendyol" in plat:
            platform_stats["Trendyol"] += ciro
        else:
            platform_stats["Hepsiburada"] += ciro

    # Kâr marjı hesapla
    for urun, stats in urun_stats.items():
        if stats["toplam_ciro"] > 0:
            stats["kar_marji"] = round((stats["kar"] / stats["toplam_ciro"]) * 100, 1)
        stats["kar"] = round(stats["kar"], 2)
        stats["toplam_ciro"] = round(stats["toplam_ciro"], 2)

    # Sırala
    sort_key = {"kar": "kar", "ciro": "toplam_ciro", "adet": "toplam_adet"}[sirala]
    urun_listesi = sorted(urun_stats.values(), key=lambda x: x[sort_key], reverse=True)

    # Kategori özet
    kategori_listesi = []
    for kat, stats in kategori_stats.items():
        marj = round((stats["kar"] / stats["ciro"]) * 100, 1) if stats["ciro"] > 0 else 0
        kategori_listesi.append({
            "kategori": kat,
            "ciro": round(stats["ciro"], 2),
            "kar": round(stats["kar"], 2),
            "adet": stats["adet"],
            "kar_marji": marj
        })
    kategori_listesi.sort(key=lambda x: x["kar"], reverse=True)

    return {
        "donem": f"Son {donem_gun} gün",
        "filtre_kategori": kategori or "Tümü",
        "toplam_ciro": round(toplam_ciro, 2),
        "toplam_kar": round(toplam_kar, 2),
        "ortalama_kar_marji": round((toplam_kar / toplam_ciro * 100) if toplam_ciro > 0 else 0, 1),
        "en_iyi_urun": urun_listesi[0] if urun_listesi else None,
        "en_kotu_urun": urun_listesi[-1] if urun_listesi else None,
        "urun_listesi": urun_listesi,
        "kategori_ozet": kategori_listesi,
        "platform_dagilim": {
            "Trendyol": round(platform_stats["Trendyol"], 2),
            "Hepsiburada": round(platform_stats["Hepsiburada"], 2)
        }
    }
