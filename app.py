import os
import joblib
import pandas as pd
import streamlit as st
from veri_tabani import baglanti_al, veritabani_kur

st.set_page_config(
    page_title="Meme Kanseri Farkındalık ve Risk Değerlendirme Sistemi",
    page_icon="🎗️",
    layout="centered",
)

veritabani_kur()

KLASOR_YOLU = os.path.dirname(os.path.abspath(__file__))
PKL_YOLU = os.path.join(KLASOR_YOLU, "bcrsd_modeller.pkl")

if not os.path.exists(PKL_YOLU):
    st.error("Model dosyası ('bcrsd_modeller.pkl') bulunamadı. Lütfen önce 'egitim.py' dosyasını çalıştırın.")
    st.stop()

paket = joblib.load(PKL_YOLU)
if "model" not in paket:
    st.error("Eski formatlı model dosyası tespit edildi. Lütfen önce güncel 'egitim.py' dosyasını çalıştırın.")
    st.stop()

model = paket["model"]
feature_cols = paket["feature_cols"]
cat_cols = paket["cat_cols"]
encoder = paket["encoder"]
karar_esigi = float(paket.get("threshold", 0.50))
metrikler = paket.get("metrics", {})
onem_listesi = paket.get("feature_importance", [])

# İlk açılışta bilgilendirme sayfasının gelmesi için oturum durumu
if "aktif_sayfa" not in st.session_state:
    st.session_state["aktif_sayfa"] = "bilgilendirme"


def tahmin_hesapla(girdi_sozlugu):
    eksik_sutunlar = [col for col in feature_cols if col not in girdi_sozlugu]
    if eksik_sutunlar:
        raise ValueError(f"Model için eksik alanlar var: {eksik_sutunlar}")

    df_girdi = pd.DataFrame([{col: girdi_sozlugu[col] for col in feature_cols}])

    if cat_cols and encoder is not None:
        df_girdi[cat_cols] = encoder.transform(df_girdi[cat_cols].astype(str))

    for c in df_girdi.columns:
        df_girdi[c] = pd.to_numeric(df_girdi[c])

    olasilik = float(model.predict_proba(df_girdi[feature_cols])[0][1]) * 100
    return round(olasilik, 1)


def verileri_haritala(yas, boy, kilo, vki, menopoz, menopoz_yasi, sigara, alkol, aktivite, aile_oykusu, hormon):
    girdi = {}
    for col in feature_cols:
        cl = col.lower()
        if "age" in cl and "menopaus" in cl:
            girdi[col] = menopoz_yasi
        elif "age" in cl:
            girdi[col] = yas
        elif "height" in cl:
            girdi[col] = boy
        elif "weight" in cl:
            girdi[col] = kilo
        elif "bmi" in cl:
            girdi[col] = vki
        elif "menopaus" in cl:
            girdi[col] = menopoz
        elif "smok" in cl:
            girdi[col] = sigara
        elif "alcohol" in cl:
            girdi[col] = alkol
        elif "activ" in cl:
            girdi[col] = aktivite
        elif "family" in cl:
            girdi[col] = aile_oykusu
        elif "hormon" in cl:
            girdi[col] = hormon
    return girdi


def risk_gerekcelerini_acikla(yas, vki, menopoz, menopoz_yasi, sigara, alkol, aile_oykusu, hormon):
    nedenler = []
    if aile_oykusu == "Yes":
        nedenler.append("Birinci derece yakınlarda meme kanseri öyküsü bulunuyor.")
    if yas >= 50:
        nedenler.append(f"Yaş ({yas}) kümülatif risk eşiği olan 50 ve üzerinde.")
    if vki >= 30:
        nedenler.append(f"Vücut Kitle İndeksi ({vki}) yüksek aralıkta yer alıyor.")
    if menopoz == "Post" and menopoz_yasi >= 52:
        nedenler.append(f"Geç menopoz yaşı ({menopoz_yasi}) uzun süreli östrojen maruziyetine işaret ediyor.")
    if menopoz == "Post" and hormon == "Yes":
        nedenler.append("Menopoz sonrası dönemde hormon tedavisi geçmişi mevcut.")
    if sigara == "Current" or alkol in ["Moderate", "High"]:
        nedenler.append("Aktif sigara veya düzenli alkol tüketimi mevcut.")
    if not nedenler:
        nedenler.append("Mevcut demografik ve yaşam tarzı verileri referans sınırlar içinde.")
    return nedenler


def bilgilendirme_sayfasi_goster():
    st.title("🎗️ Meme Kanseri Farkındalık ve Ön Bilgilendirme")
    st.write(
        "Risk değerlendirme formuna geçmeden önce meme kanseri, erken teşhis ve hekime "
        "başvurmanız gereken temel belirtiler hakkında kısa bilgilendirmeyi inceleyebilirsiniz."
    )

    with st.container(border=True):
        st.subheader("1. Meme Kanseri Nedir?")
        st.write(
            "Meme kanseri, meme dokusunu oluşturan süt bezleri veya süt kanallarındaki hücrelerin "
            "kontrolsüz şekilde çoğalmasıyla ortaya çıkan bir hastalıktır. Erken evrede tespit "
            "edildiğinde tedavi başarısı oldukça yüksektir; bu nedenle düzenli kontrol ve kişisel "
            "risk farkındalığı hayati önem taşır."
        )

    with st.container(border=True):
        st.subheader("2. Hangi Belirtilerde Vakit Kaybetmeden Doktora Başvurmalısınız?")
        st.write("Aşağıdaki bulgulardan **en az birini** fark etmeniz durumunda bir Genel Cerrahi uzmanına başvurmanız gerekir:")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                "- **Ele Gelen Kitle veya Sertlik:** Meme dokusunda veya koltuk altında ağrısız, sert ve sınırları düzensiz şişlik.\n"
                "- **Şekil ve Boyut Değişikliği:** İki meme arasında sonradan oluşan belirgin asimetri veya büyüme.\n"
                "- **Cilt Değişiklikleri:** Meme derisinde kızarıklık, kalınlaşma, çekinti veya *portakal kabuğu* görünümü."
            )
        with c2:
            st.markdown(
                "- **Meme Başı Değişiklikleri:** Meme ucunun içe doğru çökmesi, yön değiştirmesi veya kabuklanma.\n"
                "- **Meme Başı Akıntısı:** Özellikle tek memeden gelen kanlı veya şeffaf kendiliğinden akıntı.\n"
                "- **İyileşmeyen Yara:** Meme cildinde veya meme başında uzun süre geçmeyen döküntü ve pullanma."
            )

    with st.container(border=True):
        st.subheader("3. Erken Teşhis ve Tarama Önerileri")
        st.markdown(
            "- **20 Yaşından İtibaren:** Her ay (adet bitiminden 5–7 gün sonra) kendi kendine meme muayenesi.\n"
            "- **40 Yaşından İtibaren:** Hiçbir şikayet olmasa dahi düzenli klinik muayene ve hekim önerisiyle mamografi/ultrason taraması.\n"
            "- **Aile Öyküsü Varsa:** Birinci derece yakınlarında meme kanseri bulunan bireylerin tarama programına daha erken yaşta başlaması önerilir."
        )

    st.info(
        "**Önemli Tıbbi Uyarı:** Bir sonraki adımda yer alan yapay zeka destekli risk değerlendirme aracı "
        "kesin tıbbi tanı koymaz; yalnızca demografik ve yaşam tarzı verilerinize göre ön risk profilinizi "
        "oluşturarak hekim görüşmenize hazırlık sağlar."
    )

    if st.button("📋 Risk Değerlendirme Formuna Geç", type="primary", use_container_width=True):
        st.session_state["aktif_sayfa"] = "degerlendirme"
        st.rerun()


def degerlendirme_sayfasi_goster():
    if st.button("⬅️ Bilgilendirme Sayfasına Dön"):
        st.session_state["aktif_sayfa"] = "bilgilendirme"
        st.rerun()

    st.title("🎗️ Meme Kanseri Risk Değerlendirme Paneli")
    st.write("Bilgilerinizi eksiksiz doldurarak ön değerlendirmenizi görüntüleyebilir ve kaydınızı hekiminize iletebilirsiniz.")

    with st.form("tek_panel_hasta_formu", clear_on_submit=True):
        hasta_ad = st.text_input("Adınız Soyadınız", placeholder="Örn: Ayşe Yılmaz")

        c1, c2, c3 = st.columns(3)
        yas = c1.number_input("Yaş", min_value=18, max_value=100, value=45)
        boy = c2.number_input("Boy (cm)", min_value=130.0, max_value=220.0, value=165.0)
        kilo = c3.number_input("Kilo (kg)", min_value=35.0, max_value=200.0, value=68.0)
        vki = round(kilo / ((boy / 100) ** 2), 2)

        # Hasta dostu sade seçenekler -> Eğitim verisindeki gerçek kategoriler ('Pre' / 'Post')
        c4, c5 = st.columns(2)
        menopoz_secenekleri = {
            "Düzenli adet görüyorum (Menopoz öncesi)": "Pre",
            "Adetlerim düzensizleşti (Menopoz geçiş dönemi)": "Pre",
            "Menopoza girdim (1 yıldan uzun süredir adet görmüyorum)": "Post",
        }
        menopoz_etiket = c4.selectbox("Adet / Menopoz Durumunuz", list(menopoz_secenekleri.keys()))
        menopoz = menopoz_secenekleri[menopoz_etiket]

        menopoz_yasi_girdi = c5.number_input(
            "Menopoza Girdiğiniz Yaş (Sadece menopoza girdiyseniz)",
            min_value=0,
            max_value=70,
            value=0,
            help="Henüz menopoza girmediyseniz veya geçiş dönemindeyseniz 0 olarak bırakın.",
        )
        menopoz_yasi = menopoz_yasi_girdi if menopoz == "Post" else 0

        c6, c7 = st.columns(2)
        aile_secenekleri = {"Hayır": "No", "Evet (Anne, kız kardeş vb.)": "Yes"}
        aile_etiket = c6.selectbox("Ailede Meme Kanseri Öyküsü", list(aile_secenekleri.keys()))
        aile_oykusu = aile_secenekleri[aile_etiket]

        hormon_secenekleri = {"Hayır": "No", "Evet (Menopoz vb. hormon ilacı kullandım)": "Yes"}
        hormon_etiket = c7.selectbox("Hormon Tedavisi Geçmişi", list(hormon_secenekleri.keys()))
        hormon = hormon_secenekleri[hormon_etiket]

        c8, c9, c10 = st.columns(3)
        sigara_secenekleri = {"Hiç Kullanmadım": "Never", "Bıraktım": "Former", "Aktif Kullanıyorum": "Current"}
        sigara = sigara_secenekleri[c8.selectbox("Sigara Kullanımı", list(sigara_secenekleri.keys()))]

        alkol_secenekleri = {"Hiç / Çok Nadir": "Low", "Orta Düzey": "Moderate", "Sık / Düzenli": "High"}
        alkol = alkol_secenekleri[c9.selectbox("Alkol Tüketimi", list(alkol_secenekleri.keys()))]

        aktivite_secenekleri = {"Düşük (Hareketsiz)": "Low", "Orta (Haftada 2-3 gün)": "Moderate", "Yüksek (Düzenli spor)": "High"}
        aktivite = aktivite_secenekleri[c10.selectbox("Fiziksel Aktivite Düzeyi", list(aktivite_secenekleri.keys()))]

        hasta_notu = st.text_area("Şikayetiniz veya Doktora Notunuz (İsteğe Bağlı)")
        gonder_btn = st.form_submit_button("📤 Değerlendir ve Doktora Gönder", type="primary", use_container_width=True)

    if gonder_btn:
        if len(hasta_ad.strip()) < 3:
            st.warning("Lütfen adınızı ve soyadınızı girin.")
        else:
            girdi_map = verileri_haritala(
                yas, boy, kilo, vki, menopoz, menopoz_yasi, sigara, alkol, aktivite, aile_oykusu, hormon
            )
            risk_skoru = tahmin_hesapla(girdi_map)
            nedenler = risk_gerekcelerini_acikla(
                yas, vki, menopoz, menopoz_yasi, sigara, alkol, aile_oykusu, hormon
            )

            with baglanti_al() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO vaka_basvurulari (
                        hasta_id, hasta_ad, yas, boy, kilo, vki, menopoz, sigara, alkol,
                        aktivite, aile_oykusu, hormon_tedavisi, hasta_notu, hasta_risk_skoru, durum
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Beklemede')
                    """,
                    (
                        1, hasta_ad.strip(), yas, boy, kilo, vki,
                        menopoz, sigara, alkol, aktivite, aile_oykusu, hormon, hasta_notu, risk_skoru,
                    ),
                )
                yeni_vaka_id = cur.lastrowid
                conn.commit()

            st.success(
                f"✅ Sayın **{hasta_ad.strip()}**, bilgileriniz **Başvuru #{yeni_vaka_id}** numarasıyla kaydedildi "
                f"ve değerlendirme için hekiminize gönderildi."
            )

            esik_yuzde = round(karar_esigi * 100, 1)
            if risk_skoru >= esik_yuzde:
                st.warning(
                    f"**Ön Değerlendirme Sonucu:** Yüksek/Orta Risk Profili "
                    f"(Tahmin Skoru: **%{risk_skoru}** | Klinik Eşik: **%{esik_yuzde}**) — Hekim kontrolü önerilir."
                )
            else:
                st.info(
                    f"**Ön Değerlendirme Sonucu:** Düşük Risk Profili "
                    f"(Tahmin Skoru: **%{risk_skoru}** | Klinik Eşik: **%{esik_yuzde}**) — Rutin tarama takibi önerilir."
                )

            st.markdown("**Değerlendirme Gerekçeleri (Şeffaf Karar Açıklaması):**")
            for madde in nedenler:
                st.write(f"- {madde}")

    if metrikler:
        with st.expander("📊 Model Performans Metrikleri ve Açıklanabilirlik (XAI) Detayları"):
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("ROC-AUC", f"{metrikler.get('ROC-AUC', 0)}")
            m2.metric("Recall (Duyarlılık)", f"%{metrikler.get('Recall (%)', 0)}")
            m3.metric("F1-Score", f"%{metrikler.get('F1-Score (%)', 0)}")
            m4.metric("Specificity (Özgüllük)", f"%{metrikler.get('Specificity (%)', 0)}")

            st.caption(
                f"Aktif Karar Eşiği: {karar_esigi:.3f} | "
                f"Test Seti -> TP: {metrikler.get('TP', 0)}, TN: {metrikler.get('TN', 0)}, "
                f"FP: {metrikler.get('FP', 0)}, FN (Kaçırılan): {metrikler.get('FN (Kacirilan)', 0)}"
            )

            if onem_listesi:
                st.markdown("**Kararı En Çok Etkileyen Klinik Faktörler (XAI):**")
                df_xai = pd.DataFrame(onem_listesi).head(5)
                st.dataframe(df_xai, use_container_width=True, hide_index=True)


# SAYFA YÖNLENDİRME
if st.session_state["aktif_sayfa"] == "bilgilendirme":
    bilgilendirme_sayfasi_goster()
else:
    degerlendirme_sayfasi_goster()