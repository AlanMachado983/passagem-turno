"""Rótulos de exibição; nunca altera identificadores ou registros persistidos."""
import unicodedata

def chave_nome(nome):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(nome or '').upper()) if not unicodedata.combining(c))

NOMES = {
    'ALAN MACHADO DO NASCIMENTO':'Alan Machado',
    'LUCIANO ALVES DA SILVA JUNIOR':'Luciano Alves',
    'FRANCISCO FERREIRA CARNEIRO JUNIOR':'Francisco Carneiro',
}

def nome_lider(nome):
    if not nome:
        return ''
    chave=chave_nome(nome)
    if chave in NOMES:
        return NOMES[chave]
    partes=str(nome).strip().split()
    while partes and chave_nome(partes[-1]) in ('JUNIOR','JR','FILHO','NETO'):
        partes.pop()
    if not partes:
        return str(nome)
    partes=[p for p in partes if p.lower() not in ('de','da','do','das','dos')]
    return (partes[0]+' '+partes[-1]).title() if len(partes)>1 else partes[0].title()

def nome_turno(turno):
    codigo=str(turno)
    if codigo in ('A','B','C','D'):
        return '2x2 '+codigo
    if codigo.upper().startswith('2X2 '):
        return '2x2 '+codigo[4:]
    return {'T1':'1º Turno','T2':'2º Turno','T3':'3º Turno'}.get(codigo,codigo)
