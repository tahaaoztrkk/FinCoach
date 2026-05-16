"""
İçerik Ajanı — SEO uyumlu Türkçe ürün açıklaması üretir.
Gemini function_calling tool olarak tanımlanır.
"""

# ─── Gemini Tool Şeması ────────────────────────────────────────────────────────
TOOL_DEFINITION = {
    "name": "urun_aciklamasi_uret",
    "description": (
        "Verilen ürün bilgilerine göre Trendyol/Hepsiburada formatına uygun, "
        "SEO uyumlu Türkçe ürün başlığı ve açıklaması üretir."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "urun_adi": {
                "type": "string",
                "description": "Ürünün adı veya modeli (örn: 'Sony WH-CH520 Kulaklık')"
            },
            "kategori": {
                "type": "string",
                "description": "Ürün kategorisi (örn: 'Elektronik', 'Aksesuar')"
            },
            "ozellikler": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Ürünün öne çıkan özellikleri listesi"
            },
            "ton": {
                "type": "string",
                "enum": ["profesyonel", "samimi", "premium"],
                "description": "Açıklamanın tonu"
            }
        },
        "required": ["urun_adi", "kategori"]
    }
}


# ─── Prompt Üretici (Gemini'ye gönderilecek) ──────────────────────────────────
def urun_aciklamasi_prompt_olustur(
    urun_adi: str,
    kategori: str,
    ozellikler: list[str] | None = None,
    ton: str = "profesyonel"
) -> str:
    ton_aciklamalari = {
        "profesyonel": "resmi ve güven veren bir dil kullan",
        "samimi": "sıcak, arkadaşça ve samimi bir dil kullan",
        "premium": "lüks, kalite vurgulayan ve sofistike bir dil kullan"
    }
    ton_mesaj = ton_aciklamalari.get(ton, "profesyonel bir dil kullan")

    ozellik_metni = ""
    if ozellikler:
        ozellik_metni = "\nÖne çıkan özellikler:\n" + "\n".join(f"- {o}" for o in ozellikler)

    return f"""Sen bir Türk e-ticaret platformu SEO uzmanısın.
Aşağıdaki ürün için Trendyol ve Hepsiburada'ya uygun, SEO uyumlu bir ürün sayfası içeriği oluştur.
Dil: Türkçe. Ton: {ton_mesaj}.

Ürün: {urun_adi}
Kategori: {kategori}{ozellik_metni}

Lütfen şu formatta üret:

## BAŞLIK (max 100 karakter, anahtar kelime odaklı)
[başlık buraya]

## KISA AÇIKLAMA (2-3 cümle, dikkat çekici)
[kısa açıklama buraya]

## ÜRÜN ÖZELLİKLERİ (madde madde, 5-8 madde)
• [özellik 1]
• [özellik 2]
...

## TAM AÇIKLAMA (150-200 kelime, SEO anahtar kelimeler dahil)
[tam açıklama buraya]

## ANAHTAR KELİMELER (10 adet, virgülle ayrılmış)
[anahtar kelimeler]
"""


def urun_aciklamasi_uret(
    urun_adi: str,
    kategori: str,
    ozellikler: list[str] | None = None,
    ton: str = "profesyonel"
) -> dict:
    """Bu fonksiyon prompt hazırlar; Gemini çıktısı orchestrator tarafından işlenir."""
    prompt = urun_aciklamasi_prompt_olustur(urun_adi, kategori, ozellikler, ton)
    return {
        "urun_adi": urun_adi,
        "kategori": kategori,
        "ton": ton,
        "gemini_prompt": prompt
    }
