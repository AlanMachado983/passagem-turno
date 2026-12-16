"""Indicadores de presença consistentes entre os painéis de consulta."""
from supervisor_panel import percentual_presenca


def presenca_por_grupo(dados, campos):
    agrupados=dados.groupby(campos,as_index=False,dropna=False).agg(
        Passagens=('id','count'),Efetivo=('Efetivo','sum'),Ausencias=('Ausencias_total','sum'))
    def percentual(linha):
        parte=dados
        for campo in campos:
            parte=parte[parte[campo]==linha[campo]]
        valor=percentual_presenca(parte)
        return round(valor,2) if valor is not None else None
    agrupados['Absenteísmo (%)']=agrupados.apply(percentual,axis=1)
    return agrupados
