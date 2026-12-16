"""Tela inicial com dados registrados; sem metas ou dados demonstrativos."""
from datetime import timedelta
from operational_rules import ciclo_operacional

OPERACOES = ('CDA 01 - Separação', 'CDA 01 - Carregamento', 'CDA 02', 'Estoque')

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

def mostrar_central(st, query, agora, abrir_nova):
    st.header('Central Logística 360°')
    periodo = st.radio('Acompanhamento', ['Fechamento de ontem', 'Operação de hoje'], horizontal=True)
    dia = agora.date()-timedelta(days=periodo=='Fechamento de ontem')
    st.caption(dia.strftime('%d/%m/%Y')+' · Resultados efetivamente registrados')
    st.button('＋ Nova Passagem', type='primary', on_click=abrir_nova, key='central_nova_passagem')
    dados = query('SELECT * FROM passagens WHERE excluido_em IS NULL AND data BETWEEN ? AND ? ORDER BY id',
                  (str(dia-timedelta(days=1)),str(dia)))
    registros = registros_do_dia(dados.to_dict('records'),dia) if not dados.empty else []
    atencao = [r for r in registros if 'atenção' in str(r.get('status','')).lower()]
    criticos = [r for r in registros if any(t in str(r.get('status','')).lower() for t in ('crítico','critico'))]
    indice = absenteismo(registros)
    cols = st.columns(4)
    for col, nome, valor in zip(cols, ['Passagens registradas','Absenteísmo geral','Em atenção','Críticas'],
                               [len(registros),f'{indice:.1f}%' if indice is not None else 'Indisponível',len(atencao),len(criticos)]):
        col.metric(nome,valor)
    st.subheader('Resultados por operação')
    for linha in (OPERACOES[:2],OPERACOES[2:]):
        for col, operacao in zip(st.columns(2),linha):
            with col:
                with st.container(border=True):
                    st.markdown('**'+operacao+'**')
                    parte = [r for r in registros if r['operacao']==operacao]
                    if not parte:
                        st.info('Aguardando passagem · produção não informada')
                        continue
                    st.caption(str(len(parte))+' passagem(ns) · '+', '.join(str(r['turno']) for r in parte))
                    campo, unidade = ('veiculos_carregados','veículos') if operacao=='CDA 01 - Carregamento' else ('recebimento_producao_paletes','paletes recebidos') if operacao=='Estoque' else ('cargas_realizadas','cargas')
                    st.metric('Resultado registrado',f"{sum(float(r.get(campo) or 0) for r in parte):g} {unidade}")
                    for r in parte:
                        st.caption(str(r.get('responsavel',''))+' · '+str(r.get('status','')))
    st.subheader('Radar operacional')
    ocorrencias = [r for r in registros if str(r.get('observacoes') or '').strip() or str(r.get('ofensor') or '') not in ('','Sem ofensor')]
    if not ocorrencias:
        st.info('Nenhuma ocorrência destacada nas passagens disponíveis.' if registros else 'Aguardando registros para analisar a operação.')
    for r in ocorrencias:
        with st.expander(r['operacao']+' · '+str(r['turno'])+' · '+str(r.get('ofensor') or 'Observações')):
            st.write(str(r.get('observacoes') or 'Consulte o registro para os detalhes.'))
