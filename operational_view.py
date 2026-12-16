"""Consulta operacional por ciclo, sem alterações nos registros de origem."""
from datetime import timedelta
from central_home import OPERACOES, registros_do_dia, absenteismo
from operational_rules import liderancas_para_data, situacao_passagem, janela
from presentation import nome_lider, nome_turno
from central_design import painel


def equipes_do_dia(registros, dia, legados, agora):
    recebidas = {(r['operacao'], r['turno']): r for r in registros_do_dia(registros, dia)}
    equipes = {}
    for lider, config in liderancas_para_data(dia, legados).items():
        op = config.get('operacao', config['area'])
        if op == 'CDA 01':
            op = 'CDA 01 - Carregamento' if 'MARCIO' in config['supervisor'] else 'CDA 01 - Separação'
        if op not in OPERACOES:
            continue
        equipes[(op, config['turno'])] = dict(lider=lider, supervisor=config['supervisor'])
    for chave, registro in recebidas.items():
        equipes.setdefault(chave, dict(lider=registro.get('responsavel'), supervisor='Não informado'))
    resultado = []
    for (op, turno), equipe in equipes.items():
        registro = recebidas.get((op, turno))
        data_origem = dia - timedelta(days=1) if op == 'CDA 01 - Separação' and turno == 'T3' else dia
        if op == 'Estoque':
            estado = 'Concluída' if registro else 'Escala própria'
            horario = 'Escala própria do Estoque'
        else:
            try:
                estado = situacao_passagem(data_origem, turno, agora, registro is not None)
                entrada, saida = janela(data_origem, turno)
                horario = f'{entrada:%H:%M}–{saida:%H:%M}'
            except ValueError:
                estado = 'Concluída' if registro else 'Regra a conferir'
                horario = 'Não informado'
        resultado.append(dict(operacao=op, turno=turno, lider=(registro.get('responsavel') if registro else equipe['lider']),
                              supervisor=equipe['supervisor'], estado=estado, horario=horario, registro=registro))
    return resultado


def mostrar_operacional(st, query, agora, legados, converter_toneladas, resumo_whatsapp):
    import pandas as pd
    st.header('Visão Operacional')
    st.caption('Situação das equipes e resultados registrados no ciclo selecionado.')
    dia = st.date_input('Data da consulta', agora.date()-timedelta(days=agora.hour < 6), key='operacional_data')
    dados = query('SELECT * FROM passagens WHERE excluido_em IS NULL AND data BETWEEN ? AND ? ORDER BY id',
                  (str(dia-timedelta(days=1)), str(dia)))
    equipes = equipes_do_dia(dados.to_dict('records'), dia, legados, agora)
    c1, c2, c3 = st.columns(3)
    op_filtro = c1.selectbox('Operação', ['Todas']+list(OPERACOES), key='operacional_op')
    supervisores = sorted({e['supervisor'] for e in equipes})
    supervisor = c2.selectbox('Supervisor', ['Todos']+supervisores, format_func=lambda x: x if x == 'Todos' else nome_lider(x), key='operacional_supervisor')
    turnos = sorted({e['turno'] for e in equipes})
    turma = c3.selectbox('Turma / turno', ['Todos']+turnos, format_func=lambda x: x if x == 'Todos' else nome_turno(x), key='operacional_turno')
    equipes = [e for e in equipes if (op_filtro == 'Todas' or e['operacao'] == op_filtro)
               and (supervisor == 'Todos' or e['supervisor'] == supervisor)
               and (turma == 'Todos' or e['turno'] == turma)]
    for col, (rotulo, valor) in zip(st.columns(3), [
        ('Passagens recebidas', sum(e['registro'] is not None for e in equipes)),
        ('Passagens pendentes', sum(e['estado'] == 'Pendente' for e in equipes)),
        ('Equipes em andamento', sum(e['estado'] == 'Em andamento' for e in equipes))]):
        col.metric(rotulo, valor)
    st.caption('Separação CDA 01: T3 da véspera + T1/T2 da data. Folgas não geram pendências. Estoque mantém sua escala própria.')
    if not equipes:
        st.info('Nenhuma equipe corresponde aos filtros selecionados.')
    for op in OPERACOES:
        parte = [e for e in equipes if e['operacao'] == op]
        if not parte:
            continue
        st.markdown(painel(op, '<small>Acompanhamento por equipe</small>'), unsafe_allow_html=True)
        linhas = []
        for e in parte:
            r = e['registro']
            percentual = absenteismo([r]) if r else None
            linhas.append({'Turma / turno': nome_turno(e['turno']), 'Liderança': nome_lider(e['lider']),
                           'Horário': e['horario'], 'Passagem': e['estado'],
                           'Situação operacional': (r.get('status') or 'Não informada') if r else 'Não informada',
                           'Absenteísmo': f'{percentual:.1f}%' if percentual is not None else '—'})
        st.dataframe(pd.DataFrame(linhas), hide_index=True, use_container_width=True)
        for e in parte:
            r = e['registro']
            if r is None:
                continue
            with st.expander(f"{nome_turno(e['turno'])} · {nome_lider(e['lider'])} · Detalhes da passagem", expanded=False):
                if op == 'Estoque':
                    indicadores = [('Paletes recebidos', r.get('recebimento_producao_paletes')),
                                   ('Paletes abastecidos', r.get('abastecimento_picking_paletes'))]
                elif op == 'CDA 02':
                    indicadores = [('Cargas separadas', r.get('cargas_realizadas')), ('Paletes / UZs', r.get('uz_paletes'))]
                else:
                    indicadores = [('Veículos carregados' if op == 'CDA 01 - Carregamento' else 'Cargas separadas',
                                    r.get('veiculos_carregados' if op == 'CDA 01 - Carregamento' else 'cargas_realizadas')),
                                   ('Toneladas', converter_toneladas(r.get('toneladas_realizadas')))]
                for col, (rotulo, valor) in zip(st.columns(2), indicadores):
                    col.metric(rotulo, '—' if valor is None else f'{float(valor):g}')
                st.write('**Principal ofensor:**', r.get('ofensor') or 'Sem ofensor')
                st.write('**Observações:**', r.get('observacoes') or 'Sem observações')
                resumo_whatsapp(int(r['id']))
