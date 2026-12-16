"""Persistência de configuração por vigência; não altera passagens ou pessoas."""
from operational_rules import headcount_vigente

def ler_headcount(conectar, operacao, turno, dia):
    equipe = operacao + '|' + turno
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                'SELECT equipe,inicio,fim,headcount,validado '
                'FROM headcount_configuracoes WHERE equipe=? ORDER BY inicio', (equipe,))
            linhas = cursor.fetchall()
        except Exception as erro:
            if getattr(erro, 'pgcode', None) == '42P01':
                conexao.rollback()
                return None
            raise
        configs = [dict(zip(('equipe','inicio','fim','headcount','validado'), linha))
                   for linha in linhas]
        return headcount_vigente(configs, equipe, dia)
    finally:
        conexao.close()

def gravar_headcount(conectar, operacao, turno, inicio, headcount, autor, motivo, fim=None):
    """Cria configuração validada por ação explícita; não altera passagens."""
    if (not isinstance(operacao, str) or not operacao.strip() or '|' in operacao
            or not isinstance(turno, str) or not turno.strip() or '|' in turno):
        raise ValueError('Informe operação e turno válidos.')
    if not isinstance(autor, str) or not autor.strip() or not isinstance(motivo, str) or not motivo.strip():
        raise ValueError('Informe autor e motivo da configuração.')
    equipe = operacao.strip() + '|' + turno.strip()
    nova = dict(equipe=equipe, inicio=inicio, fim=fim, headcount=headcount, validado=True)
    headcount_vigente([nova], equipe, inicio)
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        # Serializes configuration writers; subsequent SELECT observes prior commits.
        cursor.execute('LOCK TABLE headcount_configuracoes IN SHARE ROW EXCLUSIVE MODE')
        cursor.execute(
            'SELECT equipe,inicio,fim,headcount,validado '
            'FROM headcount_configuracoes WHERE equipe=? ORDER BY inicio', (equipe,))
        configs = [dict(zip(('equipe','inicio','fim','headcount','validado'), linha))
                   for linha in cursor.fetchall()]
        headcount_vigente(configs + [nova], equipe, inicio)
        cursor.execute(
            'INSERT INTO headcount_configuracoes '
            '(equipe,inicio,fim,headcount,validado,autor,motivo) VALUES (?,?,?,?,?,?,?) RETURNING id',
            (equipe,inicio,fim,headcount,True,autor.strip(),motivo.strip()))
        identificador = cursor.fetchone()[0]
        conexao.commit()
        return identificador
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()

def listar_headcounts(conectar, operacao):
    """Lista configurações da operação; None indica estrutura ainda ausente."""
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "SELECT id,equipe,inicio,fim,headcount,validado,autor,motivo "
                "FROM headcount_configuracoes WHERE split_part(equipe,'|',1)=? "
                "ORDER BY equipe,inicio", (operacao,))
            linhas = cursor.fetchall()
        except Exception as erro:
            if getattr(erro, 'pgcode', None) == '42P01':
                conexao.rollback()
                return None
            raise
        return [dict(zip(('id','equipe','inicio','fim','headcount','validado','autor','motivo'), linha))
                for linha in linhas]
    finally:
        conexao.close()
