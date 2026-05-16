"""
FinShop Coach — Streamlit Dashboard (Part 1: setup + sidebar)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import plotly.express as px
import pandas as pd
import httpx

API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="FinShop Coach",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.metric-card{background:linear-gradient(135deg,#1e2130,#252a3d);border:1px solid #2d3250;border-radius:16px;padding:20px 24px;margin:6px 0;transition:transform .2s;}
.metric-card:hover{transform:translateY(-2px);}
.metric-label{color:#8b9cb6;font-size:12px;font-weight:500;text-transform:uppercase;letter-spacing:.5px;}
.metric-value{color:#e2e8f0;font-size:26px;font-weight:700;margin:4px 0;}
.metric-sub{color:#6366f1;font-size:12px;font-weight:500;}
.alert-critical{background:#3d1515;border:1px solid #ef4444;border-left:4px solid #ef4444;border-radius:10px;padding:14px 18px;margin:8px 0;color:#fca5a5;font-size:14px;}
.alert-warning{background:#3d2a0f;border:1px solid #f59e0b;border-left:4px solid #f59e0b;border-radius:10px;padding:14px 18px;margin:8px 0;color:#fcd34d;font-size:14px;}
.alert-success{background:#0f3d2a;border:1px solid #10b981;border-left:4px solid #10b981;border-radius:10px;padding:14px 18px;margin:8px 0;color:#6ee7b7;font-size:14px;}
.chat-user{background:#1e2130;border-radius:12px 12px 4px 12px;padding:12px 16px;margin:8px 0;color:#e2e8f0;}
.chat-bot{background:linear-gradient(135deg,#1a1f3a,#1e2545);border-radius:12px 12px 12px 4px;padding:12px 16px;margin:8px 0;color:#e2e8f0;border-left:3px solid #6366f1;}
.tool-badge{background:#6366f1;color:white;font-size:11px;padding:2px 8px;border-radius:20px;font-weight:600;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=60)
def api_get(endpoint: str) -> dict:
    try:
        r = httpx.get(f"{API_BASE}{endpoint}", timeout=30)
        return r.json()
    except Exception as e:
        return {"hata": str(e)}


def api_post(endpoint: str, veri: dict) -> dict:
    try:
        r = httpx.post(f"{API_BASE}{endpoint}", json=veri, timeout=60)
        return r.json()
    except Exception as e:
        return {"hata": str(e)}


def kart(label, value, sub=""):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-sub">{sub}</div>
    </div>""", unsafe_allow_html=True)


def uyari(mesaj, seviye="UYARI"):
    cls = {"KRİTİK": "alert-critical", "UYARI": "alert-warning", "BİLGİ": "alert-success"}.get(seviye, "alert-warning")
    ikon = {"KRİTİK": "🚨", "UYARI": "⚠️", "BİLGİ": "✅"}.get(seviye, "⚠️")
    st.markdown(f'<div class="{cls}">{ikon} {mesaj}</div>', unsafe_allow_html=True)


PLOTLY_LAYOUT = dict(
    paper_bgcolor="#1e2130", plot_bgcolor="#1e2130",
    font_color="#e2e8f0", margin=dict(l=0, r=0, t=30, b=0),
    xaxis=dict(gridcolor="#2d3250"), yaxis=dict(gridcolor="#2d3250")
)

# ── SİDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 FinShop Coach AI")
    st.caption("Gemini 2.0 Flash · 4 Uzman Ajan")

    if "mesajlar" not in st.session_state:
        st.session_state.mesajlar = [{
            "rol": "bot",
            "icerik": "Merhaba! Satış, nakit akışı veya ürün içerikleri hakkında soru sorabilirsin 💼",
            "tool": None
        }]

    for m in st.session_state.mesajlar:
        if m["rol"] == "kullanici":
            st.markdown(f'<div class="chat-user">👤 {m["icerik"]}</div>', unsafe_allow_html=True)
        else:
            badge = f' <span class="tool-badge">🔧 {m["tool"]}</span>' if m.get("tool") else ""
            st.markdown(f'<div class="chat-bot">🤖 {m["icerik"]}{badge}</div>', unsafe_allow_html=True)

    st.markdown("---")
    with st.form("chat_form", clear_on_submit=True):
        soru = st.text_input("Soru yazın...", placeholder="Bu ay nakit durumum nasıl?", label_visibility="collapsed")
        gonder = st.form_submit_button("Gönder 🚀", use_container_width=True)

    if gonder and soru:
        st.session_state.mesajlar.append({"rol": "kullanici", "icerik": soru, "tool": None})
        with st.spinner("Analiz ediliyor..."):
            yanit = api_post("/api/sohbet", {"soru": soru})
        if yanit.get("yanit"):
            st.session_state.mesajlar.append({
                "rol": "bot", "icerik": yanit["yanit"],
                "tool": yanit.get("kullanilan_ajan", "")
            })
        st.rerun()

    st.markdown("**Örnek sorular:**")
    for s in ["Bu ay nakit durumum nasıl?", "En çok hangi kategoride kazanıyorum?", "Kulaklık yorumları nasıl?"]:
        if st.button(s, key=f"btn_{s[:10]}", use_container_width=True):
            st.session_state.mesajlar.append({"rol": "kullanici", "icerik": s, "tool": None})
            with st.spinner("..."):
                y = api_post("/api/sohbet", {"soru": s})
            if y.get("yanit"):
                st.session_state.mesajlar.append({"rol": "bot", "icerik": y["yanit"], "tool": y.get("kullanilan_ajan", "")})
            st.rerun()

# ── BAŞLIK ───────────────────────────────────────────────────────────────────
st.markdown("""
<div style="background:linear-gradient(135deg,#1a1f3a,#0f1117);border:1px solid #2d3250;border-radius:20px;padding:24px 32px;margin-bottom:20px;">
    <h1 style="color:#e2e8f0;margin:0;font-size:30px;">💼 FinShop Coach</h1>
    <p style="color:#6366f1;margin:4px 0 0;font-size:14px;font-weight:500;">KOBİ E-Ticaret Finansal Koçu · Trendyol & Hepsiburada · Gemini 2.0 Flash</p>
</div>""", unsafe_allow_html=True)

# Uyarı banner
uyari_data = api_get("/api/uyarilar")
if uyari_data.get("cakisma_uyarisi"):
    uyari(uyari_data["cakisma_uyarisi"], "KRİTİK")
elif uyari_data.get("genel_uyarilar"):
    for u in uyari_data["genel_uyarilar"]:
        uyari(u["mesaj"], u["seviye"])

# ── SEKMELER ─────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📊 Genel Bakış", "💰 Finans", "🛒 Satış Analizi", "✍️ İçerik Üretici"])

# ── TAB 1 ────────────────────────────────────────────────────────────────────
with tab1:
    ozet = api_get("/api/dashboard-ozet")
    st.markdown("### Genel Bakış — Son 30 Gün")
    c1, c2, c3, c4 = st.columns(4)
    with c1: kart("Toplam Ciro", f"₺{ozet.get('toplam_ciro',0):,.0f}", "Son 30 gün")
    with c2: kart("Brüt Kâr", f"₺{ozet.get('toplam_kar',0):,.0f}", f"%{ozet.get('kar_marji',0):.1f} marj")
    with c3: kart("Memnuniyet", f"%{ozet.get('memnuniyet_skoru',0):.0f}", "Müşteri yorumları")
    with c4:
        nakit = ozet.get("tahmini_serbest_nakit", 0)
        kart("Serbest Nakit", f"₺{nakit:,.0f}", "⚠️ Dikkat!" if nakit < 5000 else "✅ Sağlıklı")

    st.markdown("<br>", unsafe_allow_html=True)
    col_g, col_s = st.columns([3, 1])
    with col_g:
        st.markdown("#### 📈 Günlük Gelir")
        gunluk = ozet.get("gunluk_gelir", [])
        if gunluk:
            df_g = pd.DataFrame(gunluk)
            fig = px.area(df_g, x="tarih", y="gelir", color_discrete_sequence=["#6366f1"])
            fig.update_layout(**PLOTLY_LAYOUT)
            fig.update_traces(line_color="#6366f1", fillcolor="rgba(99,102,241,0.12)")
            st.plotly_chart(fig, use_container_width=True)
    with col_s:
        st.markdown("#### ⚡ Durum")
        kart("Kritik Stok", str(ozet.get("kritik_stok_sayisi", 0)), "ürün kritik seviyede")
        kart("Acil Ödeme", str(ozet.get("acil_odeme_sayisi", 0)), "7 gün içinde")
        if ozet.get("en_iyi_urun"):
            st.markdown(f"""<div class="metric-card"><div class="metric-label">En İyi Ürün</div>
            <div style="color:#10b981;font-size:13px;font-weight:600;margin-top:6px;">🏆 {ozet['en_iyi_urun']}</div></div>""", unsafe_allow_html=True)

# ── TAB 2 ────────────────────────────────────────────────────────────────────
with tab2:
    st.markdown("### 💰 Finans & Nakit Akışı")
    col_d, _ = st.columns([1, 3])
    with col_d:
        donem = st.selectbox("Dönem", [7, 15, 30], index=2, format_func=lambda x: f"Son {x} gün")

    finans = api_post("/api/nakit-akisi", {"donem_gun": donem, "tahmin_dahil": True})
    if finans and not finans.get("hata"):
        r1, r2, r3, r4 = st.columns(4)
        with r1: kart("Toplam Gelir", f"₺{finans.get('toplam_gelir',0):,.0f}", f"Son {donem} gün")
        with r2: kart("Brüt Kâr", f"₺{finans.get('brut_kar',0):,.0f}", "Komisyon öncesi")
        with r3: kart("Platform Komisyonu", f"₺{finans.get('platform_komisyon_tahmini',0):,.0f}", "~%12 tahmini")
        with r4:
            sn = finans.get("tahmini_serbest_nakit", 0)
            kart("Serbest Nakit", f"₺{sn:,.0f}", "⚠️ Düşük!" if sn < 5000 else "✅ Yeterli")

        st.markdown("---")
        fc1, fc2 = st.columns([2, 1])
        with fc1:
            st.markdown("#### 📅 Yaklaşan Ödemeler")
            odemeler = finans.get("yaklasan_odemeler", [])
            if odemeler:
                df_o = pd.DataFrame(odemeler)
                df_o["Ödeme Türü"] = df_o["tur"]
                df_o["Tutar"] = df_o["tutar"].apply(lambda x: f"₺{x:,.0f}")
                df_o["Vade"] = df_o["vade_tarihi"]
                df_o["Kalan Süre"] = df_o["gun_kaldi"].apply(lambda x: f"{x} gün")
                df_o["Öncelik"] = df_o["oncelik"]
                st.dataframe(df_o[["Ödeme Türü","Tutar","Vade","Kalan Süre","Öncelik"]], use_container_width=True, hide_index=True)
        with fc2:
            st.markdown("#### 🥧 Gider Dağılımı")
            if odemeler:
                df_pie = pd.DataFrame(odemeler)
                fig_pie = px.pie(df_pie, names="tur", values="tutar", hole=0.5,
                                 color_discrete_sequence=px.colors.qualitative.Pastel)
                fig_pie.update_layout(paper_bgcolor="#1e2130", font_color="#e2e8f0",
                                      margin=dict(l=0,r=0,t=20,b=0))
                st.plotly_chart(fig_pie, use_container_width=True)

        st.markdown("#### 🚨 Uyarılar")
        for u in finans.get("uyarilar", []):
            uyari(u["mesaj"], u["seviye"])
        if not finans.get("uyarilar"):
            uyari("Nakit akışı sağlıklı görünüyor!", "BİLGİ")

        st.markdown("---")
        st.markdown("#### 📦 Kritik Stok")
        stok = uyari_data.get("kritik_stok", [])
        if stok:
            df_stok = pd.DataFrame(stok).rename(columns={"urun":"Ürün","stok":"Mevcut","esik":"Kritik Eşik","yenileme_gun":"Yenileme (gün)"})
            st.dataframe(df_stok, use_container_width=True, hide_index=True)
        else:
            uyari("Tüm ürünlerin stok seviyeleri normal.", "BİLGİ")

# ── TAB 3 ────────────────────────────────────────────────────────────────────
with tab3:
    st.markdown("### 🛒 Satış & Kâr Analizi")
    sa1, sa2, sa3 = st.columns(3)
    with sa1: s_donem = st.selectbox("Dönem", [7,15,30], index=2, format_func=lambda x: f"Son {x} gün", key="sd")
    with sa2: s_kat = st.selectbox("Kategori", ["Tümü","Elektronik","Aksesuar","Mobilya & Ofis"], key="sk")
    with sa3: s_sirala = st.selectbox("Sırala", ["kar","ciro","adet"],
                                       format_func=lambda x: {"kar":"Kâra Göre","ciro":"Ciroya Göre","adet":"Adede Göre"}[x], key="ss")

    satis = api_post("/api/satis-analizi", {
        "donem_gun": s_donem,
        "kategori": None if s_kat=="Tümü" else s_kat,
        "sirala": s_sirala
    })

    if satis and not satis.get("hata"):
        sm1, sm2, sm3 = st.columns(3)
        with sm1: kart("Toplam Ciro", f"₺{satis.get('toplam_ciro',0):,.0f}")
        with sm2: kart("Toplam Kâr", f"₺{satis.get('toplam_kar',0):,.0f}")
        with sm3: kart("Ort. Kâr Marjı", f"%{satis.get('ortalama_kar_marji',0):.1f}")

        st.markdown("---")
        sg1, sg2 = st.columns(2)
        with sg1:
            st.markdown("#### 📊 Kategori Bazlı Kâr")
            kat_data = satis.get("kategori_ozet", [])
            if kat_data:
                df_kat = pd.DataFrame(kat_data)
                fig_bar = px.bar(df_kat, x="kategori", y="kar",
                                 color="kar_marji", color_continuous_scale="Viridis",
                                 text=df_kat["kar"].apply(lambda x: f"₺{x:,.0f}"),
                                 labels={"kategori":"Kategori","kar":"Kâr (₺)","kar_marji":"Marj %"})
                fig_bar.update_layout(**PLOTLY_LAYOUT)
                st.plotly_chart(fig_bar, use_container_width=True)
        with sg2:
            st.markdown("#### 🥧 Platform Dağılımı")
            plat = satis.get("platform_dagilim", {})
            if plat:
                fig_plat = px.pie(names=list(plat.keys()), values=list(plat.values()),
                                  color_discrete_sequence=["#6366f1","#f59e0b"], hole=0.5)
                fig_plat.update_layout(paper_bgcolor="#1e2130", font_color="#e2e8f0",
                                       margin=dict(l=0,r=0,t=20,b=0))
                st.plotly_chart(fig_plat, use_container_width=True)

        st.markdown("#### 🏆 Ürün Performans Tablosu")
        urunler = satis.get("urun_listesi", [])
        if urunler:
            df_u = pd.DataFrame(urunler)[["urun","kategori","toplam_ciro","kar","kar_marji","toplam_adet"]]
            df_u.columns = ["Ürün","Kategori","Ciro (₺)","Kâr (₺)","Marj %","Adet"]
            df_u["Ciro (₺)"] = df_u["Ciro (₺)"].apply(lambda x: f"₺{x:,.0f}")
            df_u["Kâr (₺)"] = df_u["Kâr (₺)"].apply(lambda x: f"₺{x:,.0f}")
            df_u["Marj %"] = df_u["Marj %"].apply(lambda x: f"%{x:.1f}")
            st.dataframe(df_u, use_container_width=True, hide_index=True)

# ── TAB 4 ────────────────────────────────────────────────────────────────────
with tab4:
    st.markdown("### ✍️ SEO İçerik Üreticisi")
    st.caption("Trendyol & Hepsiburada formatında Türkçe ürün açıklaması üret")

    ic1, ic2 = st.columns(2)
    with ic1:
        urun_adi_inp = st.text_input("Ürün Adı", placeholder="Sony WH-CH520 Kablosuz Kulaklık")
        kategori_inp = st.selectbox("Kategori", ["Elektronik","Aksesuar","Mobilya & Ofis","Giyim","Ev & Yaşam","Spor"])
        ton_inp = st.radio("Ton", ["profesyonel","samimi","premium"], horizontal=True)
    with ic2:
        o1 = st.text_input("Özellik 1", placeholder="30 saate kadar pil ömrü")
        o2 = st.text_input("Özellik 2", placeholder="Gürültü engelleme teknolojisi")
        o3 = st.text_input("Özellik 3", placeholder="Katlanabilir tasarım")
        o4 = st.text_input("Özellik 4", placeholder="USB-C hızlı şarj")

    ozellikler = [o for o in [o1, o2, o3, o4] if o.strip()]

    if st.button("🚀 İçerik Üret", type="primary", use_container_width=True):
        if not urun_adi_inp:
            st.warning("Ürün adını girin.")
        else:
            with st.spinner("Gemini 2.0 Flash içerik üretiyor..."):
                sonuc = api_post("/api/icerik-uret", {
                    "urun_adi": urun_adi_inp,
                    "kategori": kategori_inp,
                    "ozellikler": ozellikler or None,
                    "ton": ton_inp
                })
            if sonuc.get("icerik"):
                st.success("✅ İçerik üretildi!")
                st.markdown("---")
                st.markdown(sonuc["icerik"])
                st.download_button("📥 TXT İndir", sonuc["icerik"],
                                   file_name=f"{urun_adi_inp.replace(' ','_')}.txt",
                                   mime="text/plain")
            elif sonuc.get("hata"):
                st.error(f"Hata: {sonuc['hata']}")
