"""
Yorum Ajanı — Müşteri yorumlarını Gemini ile duygu analizi yaparak özetler.
Gemini function_calling tool olarak tanımlanır.
"""
import json
from pathlib import Path
from collections import defaultdict

DATA_PATH = Path(__file__).parent.parent / "data" / "mock_data.json"


def _load_data() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Gemini Tool Şeması ────────────────────────────────────────────────────────
TOOL_DEFINITION = {
    "name": "yorum_analizi",
    "description": (
        "Ürün yorumlarını analiz ederek duygu skoru, güçlü yönler, "
        "şikayet noktaları ve genel müşteri memnuniyeti özetini üretir."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "urun_adi": {
                "type": "string",
                "description": "Belirli bir ürünü filtrele. Boş bırakılırsa tüm ürünler."
            },
            "duygu_filtresi": {
                "type": "string",
                "enum": ["pozitif", "negatif", "tumu"],
                "description": "Hangi yorumlar analiz edilsin"
            }
        },
        "required": []
    }
}


def _yildiz_to_duygu(yildiz: int) -> str:
    if yildiz >= 4:
        return "pozitif"
    elif yildiz == 3:
        return "notr"
    else:
        return "negatif"


# ─── Çekirdek Mantık ───────────────────────────────────────────────────────────
def yorum_analizi(urun_adi: str | None = None, duygu_filtresi: str = "tumu") -> dict:
    data = _load_data()
    yorumlar = data["yorumlar"]

    # Ürün filtresi
    if urun_adi:
        yorumlar = [y for y in yorumlar if urun_adi.lower() in y["urun"].lower()]

    # Duygu filtresi
    if duygu_filtresi == "pozitif":
        yorumlar = [y for y in yorumlar if y["yildiz"] >= 4]
    elif duygu_filtresi == "negatif":
        yorumlar = [y for y in yorumlar if y["yildiz"] <= 2]

    if not yorumlar:
        return {"hata": "Belirtilen kriterlere uygun yorum bulunamadı."}

    # Temel istatistikler
    toplam = len(yorumlar)
    ortalama_yildiz = sum(y["yildiz"] for y in yorumlar) / toplam
    pozitif = sum(1 for y in yorumlar if y["yildiz"] >= 4)
    notr = sum(1 for y in yorumlar if y["yildiz"] == 3)
    negatif = sum(1 for y in yorumlar if y["yildiz"] <= 2)

    # Ürün bazlı memnuniyet
    urun_memnuniyet: dict[str, list[int]] = defaultdict(list)
    for y in yorumlar:
        urun_memnuniyet[y["urun"]].append(y["yildiz"])

    urun_ozet = []
    for urun, yildizlar in urun_memnuniyet.items():
        ort = sum(yildizlar) / len(yildizlar)
        urun_ozet.append({
            "urun": urun,
            "yorum_sayisi": len(yildizlar),
            "ortalama_yildiz": round(ort, 1),
            "memnuniyet_skoru": round((ort / 5) * 100, 1)
        })
    urun_ozet.sort(key=lambda x: x["ortalama_yildiz"], reverse=True)

    # Yorumları Gemini'ye gönderilecek formatta hazırla
    yorum_metinleri = [
        f"[{y['yildiz']}⭐] {y['urun']}: {y['yorum']}"
        for y in yorumlar[:15]  # max 15 yorum
    ]

    return {
        "toplam_yorum": toplam,
        "ortalama_yildiz": round(ortalama_yildiz, 1),
        "memnuniyet_skoru": round((ortalama_yildiz / 5) * 100, 1),
        "dagilim": {
            "pozitif": pozitif,
            "notr": notr,
            "negatif": negatif
        },
        "urun_ozeti": urun_ozet,
        "yorum_metinleri": yorum_metinleri,
        "en_iyi_urun": urun_ozet[0] if urun_ozet else None,
        "en_kotu_urun": urun_ozet[-1] if urun_ozet else None,
    }
