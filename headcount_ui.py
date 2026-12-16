from presentation import nome_turno
"""Formulário de cadastro explícito; não preenche headcount preliminar."""
from headcount_store import gravar_headcount, listar_headcounts
from operational_rules import turnos_edicao

def mostrar_configuracao_headcount(st, conectar, operacao, hoje):
    with st.expander('Configurar headcount por vigência', expanded=False):
        st.caption('Cadastre apenas números validados. A vigência final é exclusiva. Passagens já registradas permanecem preservadas.')
        try:
            configuracoes = listar_headcounts(conectar, operacao)
        except Exception:
            st.error('Não foi possível consultar as configurações. Tente novamente antes de cadastrar.')
            return
        if configuracoes is None:
            st.info('Configuração de headcount ainda não disponível neste ambiente.')
            return
        if configuracoes:
            st.dataframe(configuracoes, hide_index=True, use_container_width=True)
        else:
            st.caption('Nenhuma configuração cadastrada para esta operação.')
        with st.form('config_headcount_supervisor'):
            turno = st.selectbox('Equipe / turno', turnos_edicao(operacao), format_func=nome_turno, key='hc_config_turno')
            inicio = st.date_input('Início da vigência', value=hoje, key='hc_config_inicio')
            fim = st.date_input('Fim da vigência (opcional)', value=None, key='hc_config_fim')
            valor = st.number_input('Headcount validado', min_value=0, step=1, value=0, key='hc_config_valor')
            autor = st.text_input('Responsável pela alteração', key='hc_config_autor')
            motivo = st.text_area('Motivo / referência da validação', key='hc_config_motivo')
            confirmado = st.checkbox('Confirmo a equipe, o headcount e as datas de vigência', key='hc_config_confirmado')
            salvar = st.form_submit_button('Cadastrar headcount validado')
        if not salvar:
            return
        if not confirmado:
            st.error('Confira os dados e confirme antes de cadastrar.')
            return
        if not autor.strip() or not motivo.strip():
            st.error('Informe o responsável e o motivo da alteração.')
            return
        try:
            identificador = gravar_headcount(conectar, operacao, turno, inicio, valor, autor, motivo, fim)
        except ValueError as erro:
            st.error(str(erro))
        except Exception:
            st.error('Configuração não cadastrada. Verifique a disponibilidade do banco e da estrutura de configuração.')
        else:
            st.success(f'Configuração {identificador} cadastrada. Será usada nas novas passagens dentro da vigência.')

