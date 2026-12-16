"""Consolidações da supervisão com ciclo e versões explícitos."""
from datetime import date
from operational_rules import ciclo_operacional
from central_home import absenteismo


def passagens_periodo(dados, inicio, fim):
    if dados.empty:
        return dados.copy()
    dados = dados.copy()
    dados['Data_ciclo'] = dados.apply(lambda r: ciclo_operacional(
        date.fromisoformat(str(r['data'])[:10]), r['turno'], r['operacao']), axis=1)
    dados = dados[(dados['Data_ciclo'] >= inicio) & (dados['Data_ciclo'] <= fim)]
    return dados.sort_values('id').drop_duplicates(['Data_ciclo', 'operacao', 'turno'], keep='last').copy()


def vagas_atuais(dados):
    """Último valor informado por turma; zero encerra uma vaga anterior."""
    return (dados.dropna(subset=['vagas_contratacao']).sort_values('id')
            .drop_duplicates(['operacao', 'turno'], keep='last').copy())


def percentual_presenca(dados):
    return absenteismo(dados.fillna(0).to_dict('records'))


def serie_cronologica(dados, campo_data, campos):
    import pandas as pd
    serie=dados.copy()
    serie[campo_data]=pd.to_datetime(serie[campo_data])
    return serie.groupby(campo_data)[campos].sum().sort_index()
