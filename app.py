import os
from pathlib import Path
from html import escape
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import psycopg

st.set_page_config(page_title='Bawang Merah Sumut 2025', page_icon='🧅', layout='wide')
ROOT = Path(__file__).resolve().parent
PROD_REF, AREA_REF = 52095.305, 3447.16
BURGUNDY, GREEN, GOLD = '#8B2446', '#32634D', '#C48B42'
PALETTE = [BURGUNDY, GREEN, GOLD, '#B85A75', '#708E71', '#D9B7A1']
st.markdown('''<style>
.block-container{max-width:1450px;padding-top:2rem;padding-bottom:2rem}
[data-testid="stSidebar"]{background:#f7f0f1}
.hero{background:linear-gradient(115deg,#59152f,#8b2446 56%,#92673e);color:#fff7eb;border-radius:24px;padding:30px 34px;margin-bottom:20px}
.hero h1{font-family:Georgia,serif;font-size:clamp(30px,4vw,50px);color:#fff7eb;margin:0;padding:0;line-height:1.13}
.hero p{font-size:1.03rem;max-width:950px;margin:13px 0;line-height:1.55}
.chip{display:inline-block;border-radius:20px;background:#ffffff20;padding:6px 12px;margin:3px 6px 0 0;font-size:.85rem}
.kpi{background:#fff;border:1px solid #e9dde1;border-top:5px solid var(--accent);border-radius:18px;padding:18px 15px;min-height:142px;color:#30242c;margin-bottom:10px}
.kpi .label{font-size:.78rem;letter-spacing:.055em;text-transform:uppercase;color:#69565e;min-height:34px}
.kpi .value{font-family:Georgia,serif;font-size:clamp(24px,2.3vw,37px);font-weight:bold;color:#69203a;white-space:nowrap}
.kpi .unit{font-size:.88rem;color:#62545a;margin-top:6px}
.insight{background:#fbf0dc;border-left:5px solid #c48b42;border-radius:10px;padding:15px 20px;color:#392b23;margin:12px 0 18px;line-height:1.6}
h2,h3{font-family:Georgia,serif;color:#68223e}
</style>''', unsafe_allow_html=True)

def fmt(value, digits=0):
    if pd.isna(value): return '—'
    return f'{value:,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def url():
    try:
        return st.secrets.get('DATABASE_URL', '') or os.getenv('DATABASE_URL', '')
    except (FileNotFoundError, KeyError):
        return os.getenv('DATABASE_URL', '')

@st.cache_data(ttl=600, show_spinner=False)
def load_data(dsn):
    if not dsn:
        return (pd.read_csv(ROOT/'data/kabupaten_2025.csv'), pd.read_csv(ROOT/'data/kecamatan_2025.csv'), 'CSV lokal (pratinjau)')
    out=[]
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            for table in ('bawang_merah_kabupaten','bawang_merah_kecamatan'):
                cur.execute(f'SELECT * FROM {table} WHERE tahun = %s', (2025,))
                out.append(pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description]))
    return *out, 'Neon PostgreSQL'

def derive(df):
    d=df.copy()
    for c in ('produksi_ton','luas_panen_ha'):
        d[c]=pd.to_numeric(d[c], errors='coerce')
    d['produktivitas']=d.produksi_ton.div(d.luas_panen_ha.where(d.luas_panen_ha.gt(0)))
    d['status']='Tersedia'
    d.loc[d.produksi_ton.isna() | d.luas_panen_ha.isna(), 'status']='Data belum lengkap'
    d.loc[d.produksi_ton.eq(0)&d.luas_panen_ha.eq(0),'status']='Tidak ada / nol'
    d.loc[d.produksi_ton.gt(0)&d.luas_panen_ha.eq(0),'status']='Perlu verifikasi'
    return d

def kpi(label,value,unit,accent):
    st.markdown(f'<div class="kpi" style="--accent:{accent}"><div class="label">{escape(label)}</div><div class="value">{escape(str(value))}</div><div class="unit">{escape(unit)}</div></div>',unsafe_allow_html=True)

def insight(text):
    st.markdown(f'<div class="insight">{escape(text)}</div>',unsafe_allow_html=True)

def chart(fig, height=370):
    fig.update_layout(height=height, margin=dict(l=10,r=15,t=15,b=15), font=dict(family='Arial',size=12), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', separators=',.', legend_title_text='')
    st.plotly_chart(fig,use_container_width=True,config={'displaylogo':False})

def bars(d, field, name='kabupaten', color=BURGUNDY, n=10, title=''):
    x=d.dropna(subset=[field]).nlargest(n,field).sort_values(field)
    if x.empty:
        st.info('Data untuk grafik ini belum tersedia.'); return
    fig=px.bar(x,x=field,y=name,orientation='h',text=x[field].map(lambda v:fmt(v,2)), labels={field:title or field,name:'Wilayah'},color_discrete_sequence=[color])
    fig.update_traces(textposition='outside',cliponaxis=False)
    fig.update_xaxes(rangemode='tozero',range=[0,max(x[field].max()*1.28,1)])
    chart(fig)

def export(d, filename):
    st.download_button('Unduh data CSV', d.to_csv(index=False).encode('utf-8-sig'), filename, 'text/csv',key=filename)

def table(d, district=False):
    cols=(['kabupaten','kecamatan'] if district else ['kabupaten'])+['produksi_ton','luas_panen_ha','produktivitas','status']
    st.dataframe(d[cols],hide_index=True,use_container_width=True,column_config={'kabupaten':'Kabupaten/kota','kecamatan':'Kecamatan','produksi_ton':st.column_config.NumberColumn('Produksi (ton)',format='%.3f'),'luas_panen_ha':st.column_config.NumberColumn('Luas panen (ha)',format='%.2f'),'produktivitas':st.column_config.NumberColumn('Produktivitas (ton/ha)',format='%.2f'),'status':'Status'})

with st.sidebar:
    st.title('🧅 Bawang Merah Sumut')
    st.caption('Pusat informasi hortikultura • 2025')
    if st.button('Muat ulang data',use_container_width=True):
        load_data.clear()
        st.rerun()
try:
    raw, raw_k, mode=load_data(url())
except Exception:
    st.error('Koneksi Neon gagal. Periksa DATABASE_URL, SSL, dan apakah tabel sudah diisi. Tidak ada penggantian otomatis dengan data lokal.')
    st.stop()
if raw.empty:
    st.warning('Database belum berisi data 2025. Jalankan notebook Colab terlebih dahulu.'); st.stop()
all_d=derive(raw); all_k=derive(raw_k)
with st.sidebar:
    st.markdown('**Periode statistik: 2025**')
    choices=sorted(all_d.kabupaten.tolist())
    picked=st.multiselect('Kabupaten/kota',choices,default=choices)
    st.caption('Filter berlaku pada grafik, tabel dan analisis di semua tab.')
    st.divider(); st.caption('Basis data: '+mode)
if not picked:
    st.info('Pilih minimal satu kabupaten/kota di sidebar.'); st.stop()
d=all_d[all_d.kabupaten.isin(picked)].copy(); k=all_k[all_k.kabupaten.isin(picked)].copy()
prod=d.produksi_ton.sum(min_count=1); area=d.luas_panen_ha.sum(min_count=1)
weighted=prod/area if area>0 else float('nan')
active=int(d.produksi_ton.gt(0).sum()); ranked=d[d.produksi_ton.gt(0)].sort_values('produksi_ton',ascending=False)
share=ranked.head(3).produksi_ton.sum()/prod*100 if prod>0 else 0
st.markdown(f'''<div class="hero"><h1>🧅 Bawang Merah Sumut</h1><p>Potret kekuatan sentra produksi bawang merah Sumatera Utara melalui data produksi, luas panen dan produktivitas. Mendukung akses informasi publik dan perencanaan hortikultura berbasis data.</p><span class="chip">Tahun 2025</span><span class="chip">{len(d)} kabupaten/kota terpilih</span><span class="chip">BPS &amp; statistik sektoral</span></div>''',unsafe_allow_html=True)
if mode.startswith('CSV'): st.caption('Mode pratinjau: menggunakan dataset lokal, bukan koneksi Neon.')
for col,(lab,val,unit,accent) in zip(st.columns(5),[('Total produksi',fmt(prod,2),'ton',BURGUNDY),('Luas panen',fmt(area,2),'hektar',GREEN),('Produktivitas',fmt(weighted,2),'ton/ha',GOLD),('Wilayah penghasil',f'{active}/{len(d)}','kabupaten/kota',GREEN),('Kontribusi 3 teratas',fmt(share,1)+'%','dari wilayah terpilih',BURGUNDY)]):
    with col: kpi(lab,val,unit,accent)
if len(d)==33: st.caption('Acuan agregat resmi BPS: 52.095,305 ton dan 3.447,16 ha. Total baris dapat berbeda sedikit akibat pembulatan sumber.')
tabs=st.tabs(['Ringkasan','Produktivitas','Sentra & peluang','Banding wilayah','Kecamatan','Data & kualitas'])
with tabs[0]:
    if active:
        insight(f"{', '.join(ranked.head(3).kabupaten)} menyumbang {fmt(share,1)}% produksi wilayah terpilih. {ranked.iloc[0].kabupaten} menjadi penghasil terbesar dalam pilihan ini dengan {fmt(ranked.iloc[0].produksi_ton,2)} ton.")
    else: insight('Tidak terdapat produksi bawang merah yang tercatat pada wilayah terpilih.')
    c1,c2=st.columns([1.2,1])
    with c1, st.container(border=True):
        st.subheader('10 produsen terbesar 2025'); bars(ranked,'produksi_ton',title='Produksi (ton)')
    with c2, st.container(border=True):
        st.subheader('Komposisi kontribusi produksi')
        if active:
            top=ranked.head(5)[['kabupaten','produksi_ton']].copy(); rest=ranked.iloc[5:].produksi_ton.sum()
            # build from original ranking to avoid index collisions
            top=ranked.head(5)[['kabupaten','produksi_ton']].reset_index(drop=True)
            if rest>0: top.loc[len(top)]=['Wilayah lainnya',rest]
            fig=px.pie(top,names='kabupaten',values='produksi_ton',hole=.62,color_discrete_sequence=PALETTE)
            fig.update_traces(textinfo='percent+label',textposition='inside')
            fig.add_annotation(text=fmt(prod,0)+'<br>ton',x=.5,y=.5,showarrow=False,font_size=17)
            chart(fig)
        else: st.info('Tidak ada produksi untuk ditampilkan.')
    c1,c2=st.columns(2)
    with c1, st.container(border=True):
        st.subheader('10 luas panen terbesar'); bars(d[d.luas_panen_ha.gt(0)],'luas_panen_ha',color=GREEN,title='Luas panen (ha)')
    with c2, st.container(border=True):
        st.subheader('Peta pohon produksi')
        if active:
            tree=ranked.copy(); tree['kelompok']='Wilayah terpilih'
            fig=px.treemap(tree,path=['kelompok','kabupaten'],values='produksi_ton',color='produksi_ton',color_continuous_scale=['#F4D4D9',BURGUNDY],hover_data={'produktivitas':':.2f'})
            fig.update_traces(textinfo='label+value'); chart(fig)
        else: st.info('Tidak ada produksi untuk ditampilkan.')
with tabs[1]:
    st.subheader('Produktivitas dan efisiensi hasil panen')
    valid=d[d.luas_panen_ha.gt(0)&d.produksi_ton.notna()]
    if not valid.empty:
        best=valid.nlargest(1,'produktivitas').iloc[0]
        insight(f'{best.kabupaten} memiliki produktivitas tertinggi dalam pilihan ini, yakni {fmt(best.produktivitas,2)} ton/ha. Rata-rata tertimbang pilihan: {fmt(weighted,2)} ton/ha.')
        c1,c2=st.columns(2)
        with c1, st.container(border=True):
            st.subheader('Peringkat produktivitas'); bars(valid,'produktivitas',color=GREEN,title='ton/ha')
        with c2, st.container(border=True):
            st.subheader('Luas panen versus produksi')
            fig=px.scatter(valid,x='luas_panen_ha',y='produksi_ton',size='produksi_ton',color='produktivitas',hover_name='kabupaten',color_continuous_scale=['#F4D4D9',BURGUNDY],labels={'luas_panen_ha':'Luas panen (ha)','produksi_ton':'Produksi (ton)','produktivitas':'ton/ha'})
            chart(fig)
        st.caption('Produktivitas = produksi (ton) / luas panen (ha). Ini bukan ukuran efisiensi biaya, keuntungan, atau kualitas lahan.')
    else: st.info('Tidak ada wilayah dengan luas panen positif.')
with tabs[2]:
    st.subheader('Identifikasi sentra dan peluang penguatan')
    if active:
        pareto=ranked.copy(); pareto['kumulatif']=pareto.produksi_ton.cumsum()/prod*100
        fig=go.Figure([go.Bar(x=pareto.kabupaten,y=pareto.produksi_ton,name='Produksi (ton)',marker_color=BURGUNDY),go.Scatter(x=pareto.kabupaten,y=pareto.kumulatif,name='Kontribusi kumulatif (%)',yaxis='y2',mode='lines+markers',line=dict(color=GOLD))]); fig.update_layout(yaxis_title='ton',yaxis2=dict(overlaying='y',side='right',range=[0,105],title='%'),legend=dict(orientation='h',y=1.12),xaxis_tickangle=-35); chart(fig,440)
        median=d.loc[d.luas_panen_ha.gt(0),'luas_panen_ha'].median()
        q=d[d.luas_panen_ha.gt(0)&d.produktivitas.notna()].copy()
        q['Kelompok']=['Sentra kuat' if a>=median and y>=weighted else 'Tinjau produktivitas' if a>=median else 'Potensi kajian perluasan' if y>=weighted else 'Kajian kondisi lokal' for a,y in zip(q.luas_panen_ha,q.produktivitas)]
        if not q.empty:
            fig=px.scatter(q,x='luas_panen_ha',y='produktivitas',color='Kelompok',hover_name='kabupaten',size='produksi_ton',labels={'luas_panen_ha':'Luas panen (ha)','produktivitas':'ton/ha'},color_discrete_sequence=PALETTE); fig.add_vline(x=median,line_dash='dot'); fig.add_hline(y=weighted,line_dash='dot'); chart(fig)
        st.caption('Klasifikasi eksploratif: median luas panen positif dan produktivitas tertimbang wilayah terpilih. Bukan rekomendasi perluasan otomatis; perlu kajian agroklimat, biaya, air, pasar, dan lapangan.')
    else: st.info('Tidak ada produksi untuk analisis sentra.')
with tabs[3]:
    st.subheader('Perbandingan kabupaten/kota')
    field=st.selectbox('Indikator',['produksi_ton','luas_panen_ha','produktivitas'],format_func=lambda x:{'produksi_ton':'Produksi (ton)','luas_panen_ha':'Luas panen (ha)','produktivitas':'Produktivitas (ton/ha)'}[x])
    selected=st.multiselect('Wilayah pembanding',sorted(picked),default=ranked.head(5).kabupaten.tolist() or picked[:3],key='compare')
    compare=d[d.kabupaten.isin(selected)]
    bars(compare,field,n=len(compare),title=field)
    table(compare.sort_values(field,ascending=False))
with tabs[4]:
    st.subheader('Eksplorasi kecamatan')
    st.caption('Data kecamatan dipisahkan dari agregat kabupaten sehingga tidak terjadi penghitungan ganda.')
    parent=st.selectbox('Kabupaten/kota yang ingin ditelusuri',sorted(picked),key='district_parent')
    child=k[k.kabupaten.eq(parent)].copy(); par=d[d.kabupaten.eq(parent)].iloc[0]
    if child.empty:
        st.warning('Rincian kecamatan belum dihimpun untuk wilayah ini. Data kabupaten tetap tersedia pada tab Ringkasan.')
    else:
        childsum=child.produksi_ton.sum(min_count=1)
        cov=childsum/par.produksi_ton*100 if par.produksi_ton>0 else float('nan')
        c1,c2,c3=st.columns(3); c1.metric('Kecamatan tercatat',len(child)); c2.metric('Produksi data tersedia (ton)',fmt(childsum,2)); c3.metric('Cakupan terhadap total kabupaten',fmt(cov,1)+'%' if pd.notna(cov) else '—')
        if len(child)=={'Karo':17,'Simalungun':32}.get(parent,-1) and abs(childsum-par.produksi_ton)<.01: st.success(f'Produksi seluruh {len(child)} kecamatan {parent} cocok dengan total kabupaten.')
        else: st.warning('Rincian kecamatan belum dinyatakan lengkap. Persentase cakupan volume bukan persentase jumlah kecamatan.')
        if child.luas_panen_ha.isna().any(): st.info('Luas panen sebagian/seluruh kecamatan belum tersedia; produktivitas tidak diestimasi.')
        bars(child[child.produksi_ton.gt(0)],'produksi_ton',name='kecamatan',n=15,title='Produksi (ton)')
        if child.produktivitas.notna().any():
            st.subheader('Produktivitas kecamatan (ton/ha)'); bars(child,'produktivitas',name='kecamatan',color=GREEN,n=15,title='ton/ha')
        table(child.sort_values('produksi_ton',ascending=False),district=True); export(child,'bawang_merah_kecamatan_2025.csv')
with tabs[5]:
    st.subheader('Kualitas data dan transparansi sumber')
    p_diff=all_d.produksi_ton.sum()-PROD_REF; a_diff=all_d.luas_panen_ha.sum()-AREA_REF
    ok=len(all_d)==33 and abs(p_diff)<=.05 and abs(a_diff)<=.01
    if ok: st.success('Rekonsiliasi tingkat provinsi lulus toleransi pembulatan (0,05 ton; 0,01 ha).')
    else: st.warning('Rekonsiliasi tingkat provinsi perlu ditinjau.')
    st.write(f'Jumlah baris kabupaten/kota: {len(all_d)} / 33 · Selisih produksi: {fmt(p_diff,3)} ton · Selisih luas panen: {fmt(a_diff,2)} ha.')
    table(d.sort_values('produksi_ton',ascending=False)); export(d,'bawang_merah_kabupaten_2025.csv')
    st.markdown('**Jejak sumber per baris**'); st.dataframe(d[['kabupaten','sumber_produksi','sumber_luas']],hide_index=True,use_container_width=True,column_config={'sumber_produksi':st.column_config.LinkColumn('Sumber produksi'),'sumber_luas':st.column_config.LinkColumn('Sumber luas panen')})
    st.markdown('**Catatan metodologi.** Data kabupaten/kota dihimpun dari tabel BPS yang dapat diperiksa dan salinan Buku Statistik Sektoral Sumatera Utara 2025 (tabel 5.1.33–5.1.36); beberapa angka sektoral dibulatkan. Bagian akhir tabel luas panen sektoral tidak konsisten sehingga angka kota yang terdampak menggunakan BPS dan angka nol/0,50 sesuai tabel sektoral serta rekonsiliasi. Tanda BPS “–” berarti tidak ada/nol, sedangkan data belum diperoleh tetap kosong. Tahun statistik adalah 2025, bukan tahun terbit. BPS memperbarui tabel terkait pada 25 Mei 2026. Dashboard ini bukan situs resmi pemerintah.')
    st.caption('BPS: https://sumut.bps.go.id · Salinan statistik sektoral: https://fliphtml5.com/tmvrg/BAB-5---2025_TRIAL/')
st.divider(); st.caption('Bawang Merah Sumut • Informasi hortikultura 2025 • BPS / Statistik Sektoral • Proyek independen.')
