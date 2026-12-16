"""Gestão à Vista com resultados reais e regras de ciclo preservadas."""
from datetime import timedelta
from central_home import registros_do_dia, OPERACOES
from operational_rules import presenca, situacao_passagem, turnos_painel, VIGENCIA
from presentation import nome_lider, nome_turno
from central_design import painel

def presenca_consolidada(registros):
    if not registros:
        return None
    resultado=dict(headcount=0,efetivo=0,presentes=0,faltas=0,atestados=0)
    sem_efetivo=0
    for r in registros:
        valores=[]
        for campo in ('headcount','ferias','afastamentos','folgas','ausencias','atestados'):
            numero=float(r.get(campo) or 0)
            if not numero.is_integer():
                raise ValueError('Quantidade de pessoas inválida.')
            valores.append(int(numero))
        p=presenca(*valores)
        sem_efetivo += p['efetivo']==0
        for campo in resultado:
            resultado[campo]+=p[campo]
    resultado['sem_efetivo']=sem_efetivo
    resultado['absenteismo']=(100*(resultado['faltas']+resultado['atestados'])/resultado['efetivo']
                              if resultado['efetivo'] and not sem_efetivo else None)
    return resultado

def mostrar_gdd(st,query,agora,converter_toneladas):
    import pandas as pd
    st.header('Gestão à Vista — GDD')
    st.caption('Fechamento operacional · resultados registrados · sem metas manuais')
    dia=st.date_input('Data do painel',agora.date()-timedelta(days=1),key='data_painel_dia')
    dados=query('SELECT * FROM passagens WHERE excluido_em IS NULL AND data BETWEEN ? AND ? ORDER BY id',
                (str(dia-timedelta(days=1)),str(dia)))
    registros=registros_do_dia(dados.to_dict('records'),dia) if not dados.empty else []
    st.caption('Separação CDA 01: T3 da véspera + T1/T2 da data. Demais operações: data operacional registrada. Folgas não geram pendências.')
    try:
        pessoas=presenca_consolidada(registros)
    except ValueError:
        pessoas=None
        st.warning('Há números de equipe inconsistentes. Os indicadores de presença estão indisponíveis até a correção do registro.')
    campos=[('Headcount previsto','headcount'),('Efetivo considerado','efetivo'),('Presentes','presentes'),
            ('Faltas','faltas'),('Atestados','atestados'),('Absenteísmo','absenteismo')]
    for inicio in (0,3):
        for col,(rotulo,campo) in zip(st.columns(3),campos[inicio:inicio+3]):
            valor=pessoas.get(campo) if pessoas else None
            col.metric(rotulo,'—' if valor is None else f'{valor:.1f}%' if campo=='absenteismo' else str(valor))
    if pessoas and pessoas['sem_efetivo']:
        st.info(f"{pessoas['sem_efetivo']} passagem(ns) sem efetivo válido para o percentual consolidado.")
    st.caption('Consolidação por equipe/operação e passagem. Não representa contagem nominal de pessoas únicas entre setores.')
    st.metric('Passagens recebidas',len(registros))
    resumo_status=[]
    for op in OPERACOES:
        parte=[r for r in registros if r['operacao']==op]
        st.markdown(painel(op,'<small>Resultados efetivamente registrados</small>'),unsafe_allow_html=True)
        if not parte:
            st.info('Aguardando passagem · produção não informada.')
        else:
            def total(campo):
                return sum(float(r.get(campo) or 0) for r in parte)
            if op=='CDA 01 - Separação':
                indicadores=[('Cargas separadas',total('cargas_realizadas')),
                             ('Toneladas separadas',sum(converter_toneladas(r.get('toneladas_realizadas')) for r in parte))]
            elif op=='CDA 01 - Carregamento':
                indicadores=[('Veículos carregados',total('veiculos_carregados')),
                             ('Toneladas carregadas',sum(converter_toneladas(r.get('toneladas_realizadas')) for r in parte))]
            elif op=='CDA 02':
                indicadores=[('Cargas separadas',total('cargas_realizadas')),('Paletes / UZs separados',total('uz_paletes'))]
            else:
                indicadores=[('Paletes recebidos',total('recebimento_producao_paletes')),('Paletes abastecidos',total('abastecimento_picking_paletes'))]
            for col,(rotulo,valor) in zip(st.columns(2),indicadores):
                col.metric(rotulo,f'{valor:g}')
            linhas=[]
            for r in parte:
                linhas.append({'Turma / turno':nome_turno(r['turno']),'Liderança':nome_lider(r.get('responsavel')),
                               'Situação operacional':r.get('status') or 'Não informada',
                               'Ofensor':r.get('ofensor') or 'Sem ofensor'})
            st.dataframe(pd.DataFrame(linhas),hide_index=True,use_container_width=True)
        if op=='Estoque':
            continue
        turnos=turnos_painel(dia,[r['turno'] for r in parte],incluir_5x2=op=='CDA 01 - Separação') if op!='CDA 01 - Separação' else ['T3','T1','T2']
        for turno in turnos:
            data_registro=dia-timedelta(days=1) if op=='CDA 01 - Separação' and turno=='T3' else dia
            registrada=any(r['turno']==turno for r in parte)
            try:
                estado=situacao_passagem(data_registro,turno,agora,registrada)
            except ValueError:
                estado='Concluída' if registrada else 'Regra a conferir'
            resumo_status.append({'Operação':op,'Turma / turno':nome_turno(turno),'Situação da passagem':estado})
    with st.expander('Situação das passagens por equipe',expanded=False):
        st.dataframe(pd.DataFrame(resumo_status),hide_index=True,use_container_width=True)
        st.caption('Estoque mantém suas regras próprias; os registros recebidos aparecem no bloco da operação.')
