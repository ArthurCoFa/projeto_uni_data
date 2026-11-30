from math import ceil

from db import PER_PAGE, contar_registros, get_db_connection
from flask import Blueprint, flash, redirect, render_template, request, url_for

# Cria o Blueprint que agrupa as rotas de Disciplinas e seus Pré-Requisitos
disciplinas_bp = Blueprint('disciplinas', __name__)

TABELA = 'disciplinas'

# ================================================== #
#          BLOCO 1: CRUD BÁSICO DE DISCIPLINAS       #
# ================================================== #
# ROTA 1: LISTAGEM, BUSCA E PAGINAÇÃO DE DISICPLINAS #
# ================================================== #
@disciplinas_bp.route('/disciplinas')
def pagina_disciplinas():
    """Lista as disciplinas cadastradas com busca (ID ou nome) e paginação."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))

    total_registros = contar_registros(TABELA, busca=busca)
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    # Proteção contra números de página inválidos na URL
    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('disciplinas.pagina_disciplinas', page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('disciplinas.pagina_disciplinas', page=total_paginas, busca=busca))

    offset = (page - 1) * PER_PAGE          # Cálculo do pulo

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if busca:
        if busca.isdigit():
            # Busca exata pelo ID da disciplina
            cursor.execute("SELECT d.* FROM disciplinas d WHERE d.id_disc = %s", (busca,))
        else:
            # Busca parcial pelo nome da disciplina com paginação
            query = "SELECT d.* FROM disciplinas d WHERE d.nome LIKE %s ORDER BY d.id_disc " \
            "LIMIT %s OFFSET %s"
            cursor.execute(query, ('%' + busca + '%', PER_PAGE, offset))
    else:
        # Listagem geral paginada
        query = "SELECT d.* FROM disciplinas d ORDER BY d.id_disc LIMIT %s OFFSET %s"
        cursor.execute(query, (PER_PAGE, offset))

    disciplinas = cursor.fetchall() 
    cursor.close()
    conn.close()
    
    return render_template('disciplinas.html', busca=busca, disciplinas=disciplinas, page=page, 
                            total_paginas=total_paginas)

# =================================== #
# ROTA 2: CADASTRO DE NOVA DISCIPLINA #
# =================================== #
@disciplinas_bp.route('/disciplinas/adicionar-disciplina', methods=['POST'])
def adicionar_disciplina():
    """Cadastra uma nova disciplina. Converte ementa vazia em NULL no banco."""
    nome = request.form['nome']
    ch = request.form['carga_horaria']
    creditos = request.form['creditos']
    ementa = request.form['ementa']

    if ementa == '':
        ementa = None
    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""INSERT INTO disciplinas (nome, ch, creditos, ementa) 
        VALUES (%s, %s, %s, %s)""", 
        (nome, ch, creditos, ementa))
    
    conn.commit()
    cursor.close()
    conn.close()

    flash("Disciplinas cadastrada com sucesso!", "success")
    
    return redirect(url_for('disciplinas.pagina_disciplinas'))

# ============================== #
# ROTA 3: EXCLUSÃO DE DISCIPLINA #
# ============================== #
@disciplinas_bp.route('/disciplinas/excluir-disciplina/<int:id_disc>')
def excluir_disciplina(id_disc):
    """Remove uma disciplina pelo ID."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM disciplinas WHERE id_disc = %s", (id_disc,))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Disciplina excluída com sucesso!", "success")
    return redirect(url_for('disciplinas.pagina_disciplinas'))

# ============================================= #
# ROTA 4: CARREGAR TELA DE EDIÇÃO DA DISCIPLINA #
# ============================================= #
@disciplinas_bp.route('/disciplinas/editar-disciplina/<int:id_disc>', methods=['GET'])
def editar_disciplina(id_disc):
    """Carrega o formulário de edição com os dados atuais da disciplina."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM disciplinas WHERE id_disc = %s", (id_disc,))
    disciplina = cursor.fetchone()

    cursor.close()
    conn.close()
    return render_template('editar_disciplina.html', disciplina=disciplina)

# =============================================== #
# ROTA 5: SALVAR ALTERAÇÕES DA DISCIPLINA EDITADA #
# =============================================== #
@disciplinas_bp.route('/disciplinas/atualizar-disciplina/<int:id_disc>', methods=['POST'])
def atualizar_disciplina(id_disc):
    """Atualiza os dados de uma disciplina existente."""
    nome = request.form['nome']
    ch = request.form['carga_horaria']
    creditos = request.form['creditos']
    ementa = request.form['ementa']

    if ementa == '':
        ementa = None

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE disciplinas SET nome=%s, ch=%s, creditos=%s, ementa=%s WHERE id_disc=%s", 
                   (nome, ch, creditos, ementa, id_disc))
    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Dados atualizados com sucesso!", "success")
    return redirect(url_for('disciplinas.pagina_disciplinas'))

# ========================================================= #
# BLOCO 2: GESTÃO DE PRÉ-REQUISITOS (TABELA pre_requisitos) #
# ========================================================= #
# ========================================================= #
#     ROTA 6: CARREGAR TELA DE EDIÇÃO DE PRÉ-REQUISITOS     # 
#========================================================== #
@disciplinas_bp.route('/disciplinas/editar-disciplina/<int:id_disc>/editar-pre-requisitos')
def editar_pre_requisitos(id_disc):
    """
    Exibe os pré-requisitos atuais da disciplina e lista as demais disciplinas
    elegíveis para serem adicionadas como novo pré-requisito.
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))  # Pega a página, padrão é 1

    # Conta quantas disciplinas podem ser adicionadas (excluindo a própria e as já vinculadas)
    if busca:
        if str(busca).isdigit():
            query = """
                SELECT COUNT(*) AS total FROM disciplinas
                WHERE id_disc != %s
                    AND id_disc NOT IN (SELECT id_pre_req FROM pre_requisitos WHERE id_disc = %s)
                    AND id_disc = %s
            """
            cursor.execute(query, (id_disc, id_disc, busca))
        else:
           query = """
                SELECT COUNT(*) AS total FROM disciplinas d
                WHERE id_disc != %s
                    AND id_disc NOT IN (SELECT id_pre_req FROM pre_requisitos WHERE id_disc = %s)
                    AND d.nome LIKE %s
            """
           cursor.execute(query, (id_disc, id_disc, '%' + busca + '%',))
    else:
        query = """
            SELECT COUNT(*) AS total FROM disciplinas
            WHERE id_disc != %s
                AND id_disc NOT IN (SELECT id_pre_req FROM pre_requisitos WHERE id_disc = %s)
        """
        cursor.execute(query, (id_disc, id_disc,))

    resultado = cursor.fetchall()
    total_registros = resultado[0]['total'] if resultado else 0
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    offset = (page - 1) * PER_PAGE         # Cálculo do pulo

    # Redireciona mantendo o usuário na própria tela de pré-requisitos
    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('disciplinas.editar_pre_requisitos', id_disc=id_disc, page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('disciplinas.editar_pre_requisitos', id_disc=id_disc, page=total_paginas, busca=busca))

    # Busca os pré-requisitos já cadastrados para esta disciplina
    query = """
        SELECT d.nome AS disciplina, d.id_disc AS id_d
        FROM disciplinas d
        JOIN pre_requisitos pr ON d.id_disc = pr.id_pre_req
        WHERE pr.id_disc = %s
    """
    cursor.execute(query, (id_disc,))
    pre_requisitos = cursor.fetchall()

    # Busca dados da disciplina principal para o título da página
    query = "SELECT id_disc, nome FROM disciplinas WHERE id_disc = %s"
    cursor.execute(query, (id_disc,))
    disciplina = cursor.fetchone()

    # Busca as disciplinas elegíveis para adicionar (paginadas)
    if busca:
        if busca.isdigit():
            query = """
                SELECT * FROM disciplinas
                WHERE id_disc != %s
                    AND id_disc NOT IN (SELECT id_pre_req FROM pre_requisitos WHERE id_disc = %s)
                    AND id_disc = %s
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, (id_disc, id_disc, busca, PER_PAGE, offset,))
        else:
            query = """
                SELECT * FROM disciplinas
                WHERE id_disc != %s
                    AND id_disc NOT IN (SELECT id_pre_req FROM pre_requisitos WHERE id_disc = %s)
                    AND nome LIKE %s
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, (id_disc, id_disc, '%' + busca + '%', PER_PAGE, offset))
    else:
        query = """
            SELECT * FROM disciplinas d
            WHERE id_disc != %s
                AND id_disc NOT IN (SELECT id_pre_req FROM pre_requisitos WHERE id_disc = %s)
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (id_disc, id_disc, PER_PAGE, offset))
    
    disciplinas_adicionaveis = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('editar_pre_requisitos.html', disciplinas_adicionaveis=disciplinas_adicionaveis, 
                           disciplina=disciplina, pre_requisitos=pre_requisitos, id_disc=id_disc,
                           page=page, total_paginas=total_paginas)

# ================================ #
# ROTA 7: ADICIONAR PRÉ-REQUISITOS # 
#================================= #
@disciplinas_bp.route('/disciplinas/editar-disciplina/<int:id_disc>/editar-pre-requisitos/adicionar-pre-requisito/<int:id_pre_req>', 
                      methods=['POST'])
def adicionar_pre_requisito(id_disc, id_pre_req):
    """Vincula uma disciplina como pré-requisito da disciplina atual."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = "INSERT INTO pre_requisitos (id_disc, id_pre_req) VALUES (%s, %s)"
    cursor.execute(query, (id_disc, id_pre_req))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Dados atualizados com sucesso!", "success")
    return redirect(url_for('disciplinas.editar_pre_requisitos', id_disc=id_disc))

# ============================== #
# ROTA 8: EXCLUIR PRÉ-REQUISITOS # 
#=============================== #
@disciplinas_bp.route('/disciplinas/editar-disciplina/<int:id_disc>/editar-pre-requisito/excluir-pre-requisito/<int:id_pre_req>')
def excluir_pre_requisito(id_disc, id_pre_req):
    """Remove um pré-requisito da disciplina atual."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Executa o delete usando o ID recebido na URL
    cursor.execute("DELETE FROM pre_requisitos WHERE id_disc = %s AND id_pre_req = %s", 
                    (id_disc, id_pre_req))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Disciplina excluída com sucesso!", "success")
    return redirect(url_for('disciplinas.editar_pre_requisitos', id_disc=id_disc))