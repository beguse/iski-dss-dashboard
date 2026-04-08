# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 22:36:00 2026

@author: berra
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="İSKİ KDS - Akıllı Su Yönetimi", layout="wide", page_icon="💧")

# --- VERİ YÜKLEME FONKSİYONU ---
@st.cache_data
def load_all_data():
    files = {
        "weighted": "dma_stage1_weighted.xlsx",
        "indicator": "dma_indicator_table.xlsx",
        "stage2_results": "stage2_promethee_results.xlsx",
        "best_interventions": "stage2_best_interventions.xlsx"
    }
    
    # Dosya varlık kontrolü
    for name, file_path in files.items():
        if not os.path.exists(file_path):
            return None, None, None, f"Hata: '{file_path}' bulunamadı! Tüm Excel dosyalarının kodla aynı klasörde olduğundan emin ol."

    try:
        df_weighted = pd.read_excel(files["weighted"])
        df_indicator = pd.read_excel(files["indicator"])
        df_stage2 = pd.read_excel(files["stage2_results"])
        df_best = pd.read_excel(files["best_interventions"])
        
        # Stage 1 birleştirme
        df_stage1 = pd.merge(df_weighted, df_indicator[['dma_id', 'nrw_pct', 'failure_rate_per_km', 'avg_pipe_age_years', 'avg_pressure_m']], on='dma_id')
        
        return df_stage1, df_stage2, df_best, None
    except Exception as e:
        return None, None, None, f"Veri okunurken hata oluştu: {e}"

# Verileri Çek
df_stage1, df_stage2, df_best, error_msg = load_all_data()

if error_msg:
    st.error(error_msg)
    st.stop()

# --- YAN MENÜ (NAVİGASYON) ---
st.sidebar.image("https://upload.wikimedia.org/wikipedia/tr/1/1d/%C4%B0SK%C4%B0_logo.png", width=150) # İSKİ Logosu
st.sidebar.title("KDS Menüsü")
page = st.sidebar.radio("Görünümler", ["🌍 Stratejik Analiz (Stage 1)", "🛠️ Müdahale Motoru (Stage 2)", "📊 Metodoloji"])

st.sidebar.divider()

# ==========================================
# SAYFA 1: STRATEJİK ANALİZ (STAGE 1)
# ==========================================
if page == "🌍 Stratejik Analiz (Stage 1)":
    st.title("🌍 Bölgesel Önceliklendirme ve Risk Analizi")
    st.markdown("PROMETHEE ve AHP modelleri kullanılarak İstanbul genelindeki **585 DMA'nın** operasyonel ve ekonomik yük (burden) analizi.")

    # Filtreler
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        districts = ["Tümü"] + sorted(df_stage1['district'].unique().tolist())
        selected_district = st.selectbox("İlçe Filtresi", districts)
    with col_f2:
        top_n = st.slider("Grafikte Gösterilecek Kritik DMA Sayısı", 5, 50, 20)

    # Veriyi Filtreleme
    filtered_df = df_stage1.copy()
    if selected_district != "Tümü":
        filtered_df = filtered_df[filtered_df['district'] == selected_district]

    # KPI Kartları
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Filtrelenen DMA", len(filtered_df))
    c2.metric("Ortalama NRW (%)", f"{filtered_df['nrw_pct'].mean():.1f}%")
    c3.metric("En Yüksek Yük Skoru", f"{filtered_df['weighted_burden'].max():.3f}")
    c4.metric("Ort. Arıza Oranı (km)", f"{filtered_df['failure_rate_per_km'].mean():.2f}")

    st.divider()

    # Grafikler
    col_left, col_right = st.columns([1.2, 1])

    with col_left:
        st.subheader(f"İlk {top_n} DMA: Kriter Dağılımı")
        top_df = filtered_df.sort_values("weighted_burden", ascending=False).head(top_n)
        fig_bar = px.bar(top_df, x='dma_id', y=['C_leakage', 'C_demand', 'C_transfer'],
                     labels={'value': 'Ağırlıklı Skor', 'variable': 'Kriter'},
                     color_discrete_map={'C_leakage': '#EF553B', 'C_demand': '#636EFA', 'C_transfer': '#00CC96'})
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_right:
        st.subheader("Sızıntı ve Enerji Matrisi")
        fig_scatter = px.scatter(filtered_df, x='C_leakage', y='C_transfer',
                                 size='weighted_burden', color='district',
                                 hover_name='dma_id', template="plotly_white")
        st.plotly_chart(fig_scatter, use_container_width=True)

    st.subheader("📋 Kapsamlı DMA Sıralama Listesi")
    st.dataframe(filtered_df.sort_values("weighted_rank"), use_container_width=True, hide_index=True)

# ==========================================
# SAYFA 2: MÜDAHALE MOTORU (STAGE 2)
# ==========================================
elif page == "🛠️ Müdahale Motoru (Stage 2)":
    st.title("🛠️ Müdahale Seçimi ve Alternatif Analizi")
    st.markdown("Stage 1'de belirlenen **kritik DMA'lar** için en uygun müdahale yönteminin PROMETHEE II ile seçilmesi.")

    # Sadece Stage 2'ye giren (Priority Subset) DMA'ları al
    priority_dmas = df_best['dma_id'].unique().tolist()
    
    col1, col2 = st.columns([1, 2])
    with col1:
        selected_dma = st.selectbox("🎯 Analiz Edilecek DMA'yı Seçin", priority_dmas)
        
        # Seçilen DMA'nın profilini göster
        dma_profile = df_stage1[df_stage1['dma_id'] == selected_dma].iloc[0]
        st.info(f"**Bölge:** {dma_profile['district']}\n\n"
                f"**Genel Sıralama (Stage 1):** {dma_profile['weighted_rank']}. sırada\n\n"
                f"**Kayıp-Kaçak (NRW):** %{dma_profile['nrw_pct']:.1f}\n\n"
                f"**Ort. Boru Yaşı:** {dma_profile['avg_pipe_age_years']:.1f} yıl")

    with col2:
        # En iyi müdahaleyi çek
        best_action = df_best[df_best['dma_id'] == selected_dma].iloc[0]
        st.success("### 💡 Sistem Önerisi")
        st.markdown(f"#### **{best_action['alternative']}**")
        st.write(f"**Kategori:** {best_action['family']}")
        st.write(f"**Neden Seçildi?** Bu DMA'daki baskın sorun olan '{best_action['dominant_driver']}' kriterine en uygun çözüm olarak tespit edildi. (Net Akış Skoru: {best_action['phi_net_stage2']:.3f})")

    st.divider()

    # Alternatiflerin Kıyaslanması (Grafik)
    st.subheader(f"{selected_dma} İçin Tüm Müdahale Alternatiflerinin Karşılaştırılması")
    
    dma_stage2_data = df_stage2[df_stage2['dma_id'] == selected_dma].sort_values('phi_net_stage2', ascending=False)
    
    fig_alternatives = px.bar(dma_stage2_data, x='phi_net_stage2', y='alternative', orientation='h',
                              color='phi_net_stage2', color_continuous_scale='Blues',
                              labels={'phi_net_stage2': 'PROMETHEE Net Akış Skoru', 'alternative': 'Müdahale Alternatifi'})
    fig_alternatives.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig_alternatives, use_container_width=True)

# ==========================================
# SAYFA 3: METODOLOJİ (JÜRİ ÖZEL)
# ==========================================
elif page == "📊 Metodoloji":
    st.title("📊 Model Metodolojisi ve Ağırlıklar")
    st.markdown("Bu Karar Destek Sistemi, çok kriterli karar verme (MCDM) teknikleri olan **AHP (Analytic Hierarchy Process)** ve **PROMETHEE II** entegrasyonu ile çalışmaktadır.")
    
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Stage 1: DMA Önceliklendirme Ağırlıkları (AHP)")
        fig_pie1 = px.pie(values=[0.54, 0.16, 0.30], names=['Sızıntı (Leakage)', 'Talep (Demand)', 'Transfer (Enerji)'], hole=0.4)
        st.plotly_chart(fig_pie1, use_container_width=True)
        
    with c2:
        st.subheader("Stage 2: Müdahale Kriter Ağırlıkları (AHP)")
        fig_pie2 = px.pie(values=[0.11, 0.37, 0.21, 0.11, 0.21], 
                          names=['Maliyet', 'Su Tasarrufu', 'Fizibilite', 'Etki Süresi', 'Çevresel Fayda'], hole=0.4)
        st.plotly_chart(fig_pie2, use_container_width=True)
    
    st.info("💡 **Jüri Notu:** Sistemdeki PROMETHEE tercih fonksiyonları (Preference Functions), kriterlerin yapısına uygun olarak V-Shape (Tip 3) olarak modellenmiş ve p (preference) parametreleri endüstri standartlarına göre atanmıştır.")