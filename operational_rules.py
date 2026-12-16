"""Regras puras de calendário e presença; sem conexão com banco ou Streamlit."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

FUSO = ZoneInfo('America/Sao_Paulo')
VIGENCIA = date(2026, 12, 16)
INICIO = datetime(2026, 12, 16, 6, tzinfo=FUSO)
HORARIOS_5X2 = {'T1': ('06:00', '15:24'), 'T2': ('14:20', '23:44'), 'T3': ('22:30', '07:54')}
HORARIOS_ANTIGOS = {'T1': ('06:00', '14:20'), 'T2': ('14:20', '22:53'), 'T3': ('22:35', '06:18')}

def local(instant):
    if not isinstance(instant, datetime) or instant.tzinfo is None:
        raise ValueError('Informe um horário com fuso.')
    return instant.astimezone(FUSO)

def turmas_2x2(dia):
    if dia < VIGENCIA:
        raise ValueError('Data anterior à vigência 2x2.')
    return ('A', 'B') if (dia - VIGENCIA).days % 4 < 2 else ('C', 'D')

def contexto_2x2(instant):
    instant = local(instant)
    if instant < INICIO:
        raise ValueError('Horário anterior à vigência 2x2.')
    dia = instant.date() - timedelta(days=instant.hour < 6)
    diurna, noturna = turmas_2x2(dia)
    return {'data': dia, 'turno': diurna if 6 <= instant.hour < 18 else noturna}

def janela(dia, turno):
    if turno in ('A', 'B', 'C', 'D'):
        turmas_2x2(dia)
        inicio, fim = ('06:00', '18:00') if turno in ('A', 'C') else ('18:00', '06:00')
    else:
        horarios = HORARIOS_5X2 if dia >= VIGENCIA else HORARIOS_ANTIGOS
        if turno not in horarios:
            raise ValueError('Turno não reconhecido; preservar a regra própria do Estoque.')
        inicio, fim = horarios[turno]
    entrada = datetime.combine(dia, time.fromisoformat(inicio), FUSO)
    saida = datetime.combine(dia, time.fromisoformat(fim), FUSO)
    if saida <= entrada:
        saida += timedelta(days=1)
    return entrada, saida

def trabalha(dia, turno, excecoes=None):
    """Exceções explícitas de data prevalecem, sem presumir dados de Estoque."""
    if excecoes and dia in excecoes:
        return bool(excecoes[dia])
    if turno in ('A', 'B', 'C', 'D'):
        return turno in turmas_2x2(dia)
    if turno in HORARIOS_5X2:
        return dia.weekday() < 5
    raise ValueError('Escala não reconhecida.')

def situacao_passagem(dia, turno, instant, registrada=False, excecoes=None):
    instant = local(instant)
    if registrada:
        return 'Concluída'
    if not trabalha(dia, turno, excecoes):
        return 'Folga programada'
    entrada, saida = janela(dia, turno)
    if instant < entrada:
        return 'Aguardando início'
    if instant < saida:
        return 'Em andamento'
    return 'Pendente'

def presenca(headcount, ferias=0, afastamentos=0, folgas=0, faltas=0, atestados=0):
    valores = (headcount, ferias, afastamentos, folgas, faltas, atestados)
    if any(type(v) is not int or v < 0 for v in valores):
        raise ValueError('Quantidades de pessoas devem ser inteiras e não negativas.')
    efetivo = headcount - ferias - afastamentos - folgas
    if efetivo < 0 or faltas + atestados > efetivo:
        raise ValueError('Ausências superiores ao efetivo considerado.')
    return {'headcount': headcount, 'efetivo': efetivo, 'presentes': efetivo - faltas - atestados,
            'faltas': faltas, 'atestados': atestados,
            'absenteismo': (faltas + atestados) * 100 / efetivo if efetivo else None}

def presenca_ponderada(equipes):
    """Cada item representa uma equipe única; duplicação de chave é erro."""
    vistos, efetivo, ausencias = set(), 0, 0
    for chave, numeros in equipes:
        if chave in vistos:
            raise ValueError('Equipe duplicada na consolidação.')
        vistos.add(chave)
        resultado = presenca(**numeros)
        efetivo += resultado['efetivo']
        ausencias += resultado['faltas'] + resultado['atestados']
    return ausencias * 100 / efetivo if efetivo else None

def ciclo_operacional(dia, turno, operacao):
    return dia + timedelta(days=1) if operacao == 'CDA 01 - Separação' and turno == 'T3' else dia

# Referências preliminares: não são headcount validado e não autorizam gravação.
REFERENCIAS_HC = {'CDA 02': {'A':12,'B':11,'C':12,'D':12,'T1':15,'T2':12,'T3':13},
                  'CDA 01 - Carregamento': {'A':11,'B':11,'C':12,'D':12}}

def headcount_vigente(configuracoes, equipe, dia):
    if type(dia) is not date:
        raise ValueError('Data de consulta inválida.')
    aprovadas = []
    for config in configuracoes:
        if config.get('equipe') != equipe:
            continue
        if type(config.get('validado')) is not bool:
            raise ValueError('Validação de headcount deve ser explícita.')
        if not config['validado']:
            continue
        inicio, fim = config.get('inicio'), config.get('fim')
        if type(inicio) is not date or (fim is not None and type(fim) is not date):
            raise ValueError('Datas de vigência inválidas.')
        if fim is not None and fim <= inicio:
            raise ValueError('Fim da vigência deve ser posterior ao início.')
        valor = config.get('headcount')
        if type(valor) is not int or valor < 0:
            raise ValueError('Headcount deve ser inteiro e não negativo.')
        aprovadas.append(config)
    aprovadas.sort(key=lambda c: c['inicio'])
    for anterior, atual in zip(aprovadas, aprovadas[1:]):
        if anterior.get('fim') is None or atual['inicio'] < anterior['fim']:
            raise ValueError('Configurações de headcount com vigências sobrepostas.')
    candidatos = [c for c in aprovadas if c['inicio'] <= dia
                  and (c.get('fim') is None or dia < c['fim'])]
    return candidatos[0]['headcount'] if candidatos else None

def liderancas_novas(legados_estoque):
    """Mantém Estoque intacto, substituindo apenas a posição de Anilson."""
    resultado = {nome: dict(config) for nome, config in legados_estoque.items()}
    anilson = [nome for nome in resultado if nome.startswith('ANILSON')]
    if len(anilson) != 1:
        raise ValueError('Não foi possível identificar a posição de Anilson no Estoque.')
    resultado['MÁRIO GODOY'] = resultado.pop(anilson[0])
    grupos = [
        ('CDA 02', 'FRANCISCO FERREIRA CARNEIRO JUNIOR', '2x2',
         [('ANILSON PEDROSO','A'),('LUCIANO ALVES','B'),('ALAN MACHADO DO NASCIMENTO','C'),('VINICIUS LEONEL','D')]),
        ('CDA 01 - Carregamento', 'MARCIO HENRIQUE SCHAFFER', '2x2',
         [('GUILHERME DE ARAUJO PEREIRA SILVA','A'),('GUSTAVO DIAS DOS SANTOS','B'),('WESLEY VITOR RODRIGUES','C'),('BRUNO RICARDO DE OLIVEIRA MELO','D')]),
        ('CDA 01 - Separação', 'ANDRÉ FORTUNATO', '5x2',
         [('ALISON RIBEIRO DE OLIVEIRA','T1'),('LUIZ FELIPE DA SILVA DOMINGUES','T2'),('ANDERSON DE MELO ALMEIDA','T3')]),
    ]
    for operacao, supervisor, escala, equipe in grupos:
        for nome, turno in equipe:
            resultado[nome] = {'operacao':operacao,'supervisor':supervisor,'escala':escala,'turno':turno}
    return resultado

def liderancas_para_data(dia, legados):
    if dia < VIGENCIA:
        return {nome: {'area': area, 'supervisor': supervisor, 'turno': turno}
                for nome, (area, supervisor, turno) in legados.items()}
    estoque = {nome: {'area': area, 'operacao': 'Estoque', 'supervisor': supervisor,
                      'turno': turno, 'escala': '2x2'}
               for nome, (area, supervisor, turno) in legados.items() if area == 'Estoque'}
    resultado = liderancas_novas(estoque)
    for config in resultado.values():
        config.setdefault('area', 'CDA 01' if config['operacao'].startswith('CDA 01') else config['operacao'])
    return resultado

def turnos_edicao(operacao, turno_original=None):
    """Oferece correção explícita sem reclassificar registros existentes."""
    if operacao == 'Estoque':
        turnos = ['2X2 1A', '2X2 1B', '2X2 2A', '2X2 2B']
    elif operacao in ('CDA 02', 'CDA 01 - Carregamento'):
        turnos = ['T1', 'T2', 'T3', 'A', 'B', 'C', 'D']
    else:
        turnos = ['T1', 'T2', 'T3']
    if turno_original and turno_original not in turnos:
        turnos.append(turno_original)
    return turnos

def turnos_painel(dia, registrados=(), incluir_5x2=True):
    """Mostra escalas previstas e preserva códigos registrados para conferência."""
    if dia < VIGENCIA:
        turnos = ['T3', 'T1', 'T2']
    else:
        turnos = (['T1', 'T2', 'T3'] if incluir_5x2 else []) + list(turmas_2x2(dia))
    for turno in registrados:
        if turno and turno not in turnos:
            turnos.append(turno)
    return turnos

def quadro_passagens_2x2(dia, operacao, turnos_registrados, instante):
    if operacao not in ('CDA 02', 'CDA 01 - Carregamento') or dia < VIGENCIA:
        return []
    registrados = set(turnos_registrados)
    return [{'Turma': turno, 'Situação': situacao_passagem(
        dia, turno, instante, registrada=turno in registrados)}
        for turno in ('A', 'B', 'C', 'D')]
