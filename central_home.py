from presentation import nome_lider, nome_turno
"""Tela inicial com dados registrados; sem metas ou dados demonstrativos."""
from datetime import timedelta
from operational_rules import ciclo_operacional

OPERACOES = ('CDA 01 - Separação', 'CDA 01 - Carregamento', 'CDA 02', 'Estoque')

def resumo_estoque(registros, paletes, peso_kg, movimento):
    quantidade=sum(float(r.get(paletes) or 0) for r in registros)
    pesos=[r.get(peso_kg) for r in registros]
    volume=('Peso não informado' if any(v is None for v in pesos) else
            f'{sum(float(v) for v in pesos)/1000:,.1f} t'.replace(',', 'X').replace('.', ',').replace('X','.'))
    return f'{quantidade:g} paletes {movimento} · {volume}'

def registros_do_dia(registros, dia):
    ultimos = {}
    for registro in registros:
        data = registro['data']
        if not hasattr(data, 'year'):
            from datetime import date
            data = date.fromisoformat(str(data)[:10])
        if ciclo_operacional(data, registro['turno'], registro['operacao']) != dia:
            continue
        chave = (registro['operacao'], registro['turno'])
        if chave not in ultimos or registro['id'] > ultimos[chave]['id']:
            ultimos[chave] = registro
    return list(ultimos.values())

def absenteismo(registros):
    efetivo = ausencias = 0
    for r in registros:
        valores = [float(r.get(k) or 0) for k in ('headcount','ferias','afastamentos','folgas','ausencias','atestados')]
        if any(v < 0 or not v.is_integer() for v in valores):
            return None
        hc, ferias, afastamentos, folgas, faltas, atestados = valores
        equipe = hc-ferias-afastamentos-folgas
        if equipe <= 0 or faltas+atestados > equipe:
            return None
        efetivo += equipe
        ausencias += faltas+atestados
    return 100*ausencias/efetivo if efetivo else None

def resumo_doca(consultar_fluxo, dia):
    try:
        fluxo=consultar_fluxo(dia.isoformat(),'Todos')
        entradas=int(fluxo['Recebimento']['paletes'])
        saidas=int(fluxo['Carregamento']['paletes'])
        if entradas < 0 or saidas < 0:
            raise ValueError('Quantidade inválida')
        return f'{entradas+saidas} paletes na doca · {entradas} entrada / {saidas} saída'
    except Exception:
        return 'Doca: consulta indisponível'

def mostrar_central(st, query, agora, abrir_nova, consultar_fluxo=None):
    from html import escape
    from collections import Counter
    from central_design import painel
    cumprimento = 'Bom dia' if agora.hour < 12 else 'Boa tarde' if agora.hour < 18 else 'Boa noite'
    intro, periodo_col = st.columns([3,1])
    with periodo_col:
        periodo = st.selectbox('Período da operação', ['Fechamento de ontem', 'Operação de hoje'],label_visibility='collapsed')
    dia = agora.date()-timedelta(days=periodo=='Fechamento de ontem')
    with intro:
        st.markdown(f'<div class="cl-welcome"><h2>{cumprimento}, Liderança!</h2><p>Resultado da operação e principais pontos de atenção · {dia.strftime("%d/%m/%Y")}</p></div>',unsafe_allow_html=True)
    dados = query('SELECT * FROM passagens WHERE excluido_em IS NULL AND data BETWEEN ? AND ? ORDER BY id',
                  (str(dia-timedelta(days=7)),str(dia)))
    todos = dados.to_dict('records') if not dados.empty else []
    registros = registros_do_dia(todos,dia)
    atencao = [r for r in registros if 'atenção' in str(r.get('status','')).lower()]
    criticos = [r for r in registros if any(t in str(r.get('status','')).lower() for t in ('crítico','critico'))]
    indice = absenteismo(registros)
    kpis = [('♧','Passagens recebidas',str(len(registros)),''),
            ('♧','Absenteísmo',f'{indice:.1f}%' if indice is not None else '—','cl-gray'),
            ('⚠','Ocorrências · atenção',str(len(atencao)),''),
            ('!','Ocorrências · críticas',str(len(criticos)),'cl-red')]
    cards = ''.join(f'<div class="cl-kpi"><div class="cl-kpi-icon {cor}">{icone}</div><div><div class="cl-kpi-label">{nome}</div><div class="cl-kpi-value">{valor}</div><small>Passagens da data</small></div></div>' for icone,nome,valor,cor in kpis)
    principal, acao = st.columns([4,1],vertical_alignment='center')
    with principal:
        st.markdown('<div class="cl-kpis">'+cards+'</div>',unsafe_allow_html=True)
    with acao:
        st.button('＋ Nova Passagem',type='primary',on_click=abrir_nova,key='central_nova_passagem',use_container_width=True)
    def total(parte,campo):
        return sum(float(r.get(campo) or 0) for r in parte)
    def peso(parte):
        valores=[float(r.get('toneladas_realizadas') or 0) for r in parte]
        return sum(v/1000 if abs(v)>=10000 else v for v in valores)
    linhas=[]
    for operacao in OPERACOES:
        parte=[r for r in registros if r['operacao']==operacao]
        nome='CDA 02 — Expedição' if operacao=='CDA 02' else 'Estoque — Mov. interna' if operacao=='Estoque' else operacao.replace(' - ',' — ')
        if operacao=='CDA 02':
            resultado=f"{total(parte,'cargas_realizadas'):g} cargas" if parte else 'Cargas não informadas'
            adicional=resumo_doca(consultar_fluxo,dia) if consultar_fluxo else 'Doca: consulta indisponível'
            status='Crítico' if any(r in criticos for r in parte) else 'Atenção' if any(r in atencao for r in parte) else 'Normal' if parte else 'Aguardando'
            cor='danger' if status=='Crítico' else 'warn' if status=='Atenção' else 'pending' if not parte else ''
            linhas.append(f'<tr><td>{escape(nome)}</td><td>{escape(resultado)}</td><td>{escape(adicional)}</td><td><span class="cl-badge {cor}">{status}</span></td></tr>')
            continue
        if not parte:
            linhas.append('<tr><td>'+escape(nome)+'</td><td colspan="2">Não informado</td><td><span class="cl-badge pending">Aguardando</span></td></tr>')
            continue
        status='Crítico' if any(r in criticos for r in parte) else 'Atenção' if any(r in atencao for r in parte) else 'Normal'
        cor='danger' if status=='Crítico' else 'warn' if status=='Atenção' else ''
        if operacao=='Estoque':
            resultado=resumo_estoque(parte,'recebimento_producao_paletes','recebimento_producao_kg','recebidos')
            adicional=resumo_estoque(parte,'abastecimento_picking_paletes','abastecimento_picking_kg','abastecidos')
        else:
            campo,unidade=('veiculos_carregados','veículos') if operacao=='CDA 01 - Carregamento' else ('cargas_realizadas','cargas')
            resultado=f'{total(parte,campo):g} {unidade}'
            adicional=f'{peso(parte):,.1f} t'.replace(',', 'X').replace('.', ',').replace('X','.') if operacao.startswith('CDA 01') else '—'
        linhas.append(f'<tr><td>{escape(nome)}</td><td>{escape(resultado)}</td><td>{escape(adicional)}</td><td><span class="cl-badge {cor}">{status}</span></td></tr>')
    ocorrencias=[r for r in registros if r in atencao or r in criticos or str(r.get('ofensor') or '').strip() not in ('','Sem ofensor')]
    ocorrencias.sort(key=lambda r:(r not in criticos,str(r.get('ofensor') or '') in ('','Sem ofensor')))
    radar=''.join('<div class="cl-radar"><b>'+('🔴 ' if r in criticos else '⚠ ')+escape(str(r.get('ofensor')) if str(r.get('ofensor') or '') not in ('','Sem ofensor') else str(r.get('observacoes') or 'Operação em atenção')[:80])+'</b><small>'+escape(r['operacao'])+' · '+escape(nome_turno(r['turno']))+'</small></div>' for r in ocorrencias[:3])
    if not radar:
        radar='<div class="cl-empty">'+('Nenhuma ocorrência destacada nas passagens disponíveis.' if registros else 'Aguardando passagens para analisar a operação.')+'</div>'
    esquerda,direita=st.columns([3,2])
    with esquerda:
        st.markdown(painel('Resultados por operação — '+dia.strftime('%d/%m/%Y'),'<table class="cl-table">'+''.join(linhas)+'</table>'),unsafe_allow_html=True)
    with direita:
        st.markdown(painel('Radar operacional',radar),unsafe_allow_html=True)
    semana=[]
    for i in range(6,-1,-1):
        data=dia-timedelta(days=i)
        semana.append((data,registros_do_dia(todos,data)))
    ofensores=Counter(str(r.get('ofensor')).strip() for _,rs in semana for r in rs if str(r.get('ofensor') or '').strip() not in ('','Sem ofensor'))
    esquerda,direita=st.columns([1,1])
    with esquerda:
        st.markdown(painel('Evolução operacional — CDA 02','<small>Cargas registradas · últimos 7 dias</small>'),unsafe_allow_html=True)
        pontos=[{'Data':data.strftime('%d/%m'),'Cargas':total([r for r in rs if r['operacao']=='CDA 02'],'cargas_realizadas')} for data,rs in semana if any(r['operacao']=='CDA 02' for r in rs)]
        if pontos:
            st.vega_lite_chart({'data':{'values':pontos},'mark':{'type':'bar','color':'#ffbd00','cornerRadiusTopLeft':5,'cornerRadiusTopRight':5},'encoding':{'x':{'field':'Data','type':'ordinal','sort':None,'axis':{'labelAngle':0}},'y':{'field':'Cargas','type':'quantitative'},'tooltip':[{'field':'Data'},{'field':'Cargas'}]},'height':200,'background':'#ffffff','config':{'view':{'stroke':None},'axis':{'labelColor':'#303640','titleColor':'#303640','gridColor':'#dce0e6'}}},use_container_width=True,theme=None)
            st.caption('Datas sem passagem não são apresentadas como produção zero.')
        else:
            st.info('Aguardando passagens do CDA 02 no período.')
    with direita:
        maior=max(ofensores.values(),default=1)
        barras=''.join('<div class="cl-offender"><b>'+escape(nome)+'</b><div class="cl-track"><div class="cl-fill" style="width:'+str(100*quantidade/maior)+'%"></div></div><b>'+str(quantidade)+'</b></div>' for nome,quantidade in ofensores.most_common(5))
        st.markdown(painel('Principais ofensores — últimos 7 dias',barras or '<div class="cl-empty">Nenhum ofensor identificado nas passagens disponíveis.</div>'),unsafe_allow_html=True)
    analise=(f'{ofensores.most_common(1)[0][0]} é o ofensor mais registrado no período: {ofensores.most_common(1)[0][1]} passagem(ns).' if ofensores else 'Ainda não há ocorrências suficientes para identificar o principal ofensor do período.')
    st.markdown('<div class="cl-analysis"><b>💡 Análise automática</b><span>'+escape(analise)+'</span></div>',unsafe_allow_html=True)
