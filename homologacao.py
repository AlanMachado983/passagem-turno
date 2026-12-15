"""Standalone prototype: no production imports, credentials or network calls."""
import streamlit as st
from datetime import date, timedelta
import pandas as pd

st.set_page_config(page_title="Central Logística 360° | Homologação",layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"] {background:#171717;}
[data-testid="stSidebar"] * {color:#fff;}
[data-testid="stMetric"] {background:#f5f5f5;border:1px solid #ddd;border-radius:12px;padding:16px;color:#171717;}
.stButton button {background:#f5bd19;color:#171717;border:0;font-weight:700;}
</style>""",unsafe_allow_html=True)
st.sidebar.title("ADIMAX")
st.sidebar.caption("Central Logística 360°")
page=st.sidebar.radio("Navegação",["Central","Nova Passagem","Histórico de teste"])
st.warning("HOMOLOGAÇÃO — dados exclusivamente fictícios; sem conexão com produção.")
if "registros_teste" not in st.session_state:
    st.session_state.registros_teste=[]
if page=="Central":
    st.title("Central Logística 360°")
    periodo=st.radio("Período",["Ontem","Hoje"],horizontal=True)
    dia=date.today()-timedelta(days=periodo=="Ontem")
    st.caption(dia.strftime("%d/%m/%Y")+" • Demonstração")
    registros=[r for r in st.session_state.registros_teste if r["Data"]==dia]
    hc=sum(r["Previstos"] for r in registros)
    aus=sum(r["Faltas"]+r["Atestados"] for r in registros)
    for col,label,val in zip(st.columns(4),["Passagens de teste","Previstos","Presentes","Absenteísmo"],[len(registros),hc,hc-aus,f"{100*aus/hc:.1f}%" if hc else "—"]):
        col.metric(label,val)
    st.subheader("Resultados por operação")
    for col,n in zip(st.columns(4),["CDA 01 - Separação","CDA 01 - Carregamento","CDA 02","Estoque"]):
        col.metric(n,sum(r["Operação"]==n for r in registros),help="Quantidade de registros fictícios")
    st.subheader("Radar operacional")
    for r in registros:
        if r["Observação"]: st.info(r["Operação"]+": "+r["Observação"])
    if not registros: st.info("Nenhuma passagem de teste neste período.")
elif page=="Nova Passagem":
    st.title("Nova passagem — simulação")
    with st.form("teste"):
        dia=st.date_input("Data operacional")
        op=st.selectbox("Operação",["CDA 01 - Separação","CDA 01 - Carregamento","CDA 02","Estoque"])
        escala=st.selectbox("Escala",["2x2","5x2"])
        turma=st.selectbox("Turma ou turno",["A","B","C","D","T1","T2","T3"])
        hc=st.number_input("Headcount fictício",min_value=1,value=12)
        faltas=st.number_input("Faltas",min_value=0,value=0)
        atestados=st.number_input("Atestados",min_value=0,value=0)
        obs=st.text_input("Observação fictícia (não inserir dados pessoais)")
        enviar=st.form_submit_button("Registrar teste")
    if enviar:
        chave=(dia,op,turma)
        if (escala=="2x2") != (turma in ["A","B","C","D"]): st.error("Escala incompatível.")
        elif faltas+atestados>hc: st.error("Ausências superiores ao efetivo.")
        elif any((r["Data"],r["Operação"],r["Turma"])==chave for r in st.session_state.registros_teste): st.error("Passagem duplicada.")
        else:
            st.session_state.registros_teste.append({"Data":dia,"Operação":op,"Turma":turma,"Previstos":hc,"Faltas":faltas,"Atestados":atestados,"Observação":obs})
            st.success("Registro fictício salvo somente nesta sessão.")
else:
    st.title("Histórico de teste")
    st.dataframe(pd.DataFrame(st.session_state.registros_teste))
st.caption("Protótipo isolado • Dados temporários da sessão • Não utilizar para operação real")
