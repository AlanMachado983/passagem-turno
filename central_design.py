"""Identidade institucional da Central; recursos existentes do aplicativo."""
import base64
from html import escape
from pathlib import Path

CSS = '''<style>
[data-testid="stAppViewContainer"]{background:#f1f2f5;color:#20242b;color-scheme:light}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:linear-gradient(160deg,#181b20,#242b38);min-width:245px;max-width:245px}
[data-testid="stSidebar"] label,[data-testid="stSidebar"] p{color:#f8f8f8}
[data-testid="stSidebar"] [role="radiogroup"] label{border-radius:9px;padding:9px 7px;margin:2px 0}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#ffce00}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{color:#16191d;font-weight:800}
.block-container{padding:1rem 1.5rem 2rem;max-width:1800px}
.cl-brand{background:#ffce00;color:#101317;font-style:italic;font-weight:950;font-size:39px;text-align:center;padding:17px 4px;border-radius:0 0 28px 0;letter-spacing:-2px;margin:-14px -10px 20px}
.cl-banner{display:flex;align-items:center;justify-content:space-between;background:#202125;color:white;border-radius:0 0 18px 18px;overflow:hidden;margin-bottom:14px;border-bottom:5px solid #ffcd00;min-height:105px}
.cl-banner-copy{padding:14px 22px;flex:1}.cl-banner h1{color:white!important;padding:0!important;margin:0;font-size:clamp(24px,2.5vw,43px);line-height:1.15;font-weight:850;white-space:nowrap}.cl-banner h1 span{color:inherit!important}.cl-banner h1 .cl-turn{color:#ffcd00!important}.cl-banner p{margin:5px 0;color:#eee;font-size:17px}.cl-banner img{width:35%;height:105px;object-fit:cover;clip-path:polygon(10% 0,100% 0,100% 100%,0 100%)}
.cl-welcome h2{font-size:27px;margin:0;padding:0!important}.cl-welcome p{margin:3px 0 10px;color:#515762}
.cl-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:8px}
.cl-kpi{background:linear-gradient(135deg,#fff,#f5f5f6);border-radius:15px;padding:15px 12px;box-shadow:0 3px 5px #17203620;border:1px solid #ddd;display:flex;gap:10px;align-items:center;min-height:100px}.cl-kpi-icon{border-radius:13px;background:#ffc400;padding:10px;font-size:26px;box-shadow:0 3px 5px #0002}.cl-kpi-label{font-size:14px;font-weight:700;line-height:1.2}.cl-kpi-value{font-size:35px;font-weight:850;line-height:1.15;color:#111}.cl-kpi small{color:#69707a}.cl-red{background:#df1824;color:#fff}.cl-gray{background:#737782;color:#fff}
.cl-panel{background:linear-gradient(140deg,#fff,#eef0f3);border:1px solid #fff;border-radius:15px;box-shadow:0 3px 6px #17203625;padding:0 14px 12px;margin:12px 0;overflow:hidden}.cl-panel-title{background:linear-gradient(110deg,#25272d,#42454d);color:#fff;font-size:19px;font-weight:800;padding:9px 14px;margin:0 -14px 8px;border-right:15px solid #ffcc00}.cl-panel-title span{color:#ffcc00;margin-right:8px}.cl-table{border-collapse:collapse;width:100%;font-size:14px}.cl-table td{border:0;padding:12px 6px;border-bottom:1px solid #d7d9df}.cl-table tr:last-child td{border-bottom:0}.cl-table td:first-child{font-weight:750}.cl-badge{white-space:nowrap;border-radius:14px;padding:4px 10px;font-size:12px;font-weight:750;background:#b6de8d;color:#153e0d}.cl-badge.warn{background:#ffd24a;color:#493500}.cl-badge.danger{background:#ffb0b5;color:#7b101a}.cl-badge.pending{background:#e0e3e8;color:#535964}
.cl-radar{padding:10px 4px;border-bottom:1px solid #d7d9df;font-size:14px}.cl-radar b{display:block}.cl-radar small{color:#606773}.cl-empty{padding:20px 5px;color:#68707b}.cl-offender{display:grid;grid-template-columns:minmax(130px,1.6fr) 1fr 25px;gap:9px;align-items:center;padding:10px 0;border-bottom:1px solid #ddd;font-size:13px}.cl-track{background:#e2e4e9;border-radius:20px;height:17px;overflow:hidden}.cl-fill{height:100%;background:linear-gradient(90deg,#ffcb00,#f5aa00);border-radius:20px}.cl-analysis{display:flex;gap:20px;background:white;border-radius:12px;border-left:9px solid #ffcb00;padding:15px;margin-top:15px;box-shadow:0 2px 5px #0001}.cl-analysis b{color:#1f232a;white-space:nowrap}
.stButton>button[kind="primary"]{background:#ffca00;color:#17191d;border:0;min-height:54px;font-size:19px;font-weight:800;box-shadow:0 3px 6px #0002;border-radius:13px}
.cl-welcome h2,.cl-kpi-label,.cl-panel,.cl-table td,.cl-radar b,.cl-offender b,.cl-analysis span{color:#20242b!important}
.cl-panel-title{color:#fff!important}
.cl-panel-title span{color:#ffcc00!important}
.cl-kpi-icon{color:#20242b}
.cl-kpi-icon.cl-red,.cl-kpi-icon.cl-gray{color:#fff}
.cl-panel small{color:#535b67!important}
[data-testid="stMain"] [data-testid="stMetric"]{background:#fff;color:#20242b;border:1px solid #d9dce2;border-radius:12px;padding:12px}
[data-testid="stMain"] [data-testid="stMetricLabel"],[data-testid="stMain"] [data-testid="stMetricValue"]{color:#20242b!important}
@media(max-width:1100px){.cl-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.cl-banner h1{white-space:normal}.cl-banner img{width:30%}.cl-kpi-value{font-size:29px}}
@media(max-width:640px){.block-container{padding:1rem}.cl-banner img{display:none}.cl-banner-copy{padding:15px}.cl-banner h1{font-size:25px}.cl-table{font-size:12px}.cl-table td{padding:9px 3px}.cl-analysis{display:block}.cl-kpi{padding:10px;gap:7px}.cl-kpi-icon{font-size:20px;padding:7px}}
</style>'''

def cabecalho(st, diretorio):
    st.markdown(CSS,unsafe_allow_html=True)
    arquivo=Path(diretorio)/'assets'/'caminhoes.png'
    imagem=''
    if arquivo.exists():
        imagem='<img alt="Frota ADIMAX" src="data:image/png;base64,'+base64.b64encode(arquivo.read_bytes()).decode()+'">'
    st.markdown('<div class="cl-banner"><div class="cl-banner-copy"><h1>Central Logística <span class="cl-turn">360°</span></h1><p>Gestão integrada de operações</p></div>'+imagem+'</div>',unsafe_allow_html=True)

def painel(titulo, conteudo):
    return '<div class="cl-panel"><div class="cl-panel-title"><span>▰</span>'+escape(titulo)+'</div>'+conteudo+'</div>'

def marca_adimax(st, diretorio):
    arquivo=Path(diretorio)/'assets'/'adimax-original.webp'
    dados=base64.b64encode(arquivo.read_bytes()).decode()
    st.markdown('<div style="text-align:center;padding:12px 0 22px"><img alt="Logotipo oficial ADIMAX" width="190" style="display:inline-block;width:190px;max-width:100%;height:auto;object-fit:contain" src="data:image/webp;base64,'+dados+'"></div>',unsafe_allow_html=True)
