from math import ceil

from db import PER_PAGE, contar_registros, get_db_connection
from flask import Blueprint, flash, redirect, render_template, request, url_for

# Cria o Blueprint que agrupa as rotas de Cursos e sua Grade Curricular
cursos_bp = Blueprint('cursos', __name__)

TABELA = 'cursos'

# ============================================= #
#         BLOCO 1: CRUD BÁSICO DE CURSOS        #
# ============================================= #
# ROTA 1: LISTAGEM, BUSCA E PAGINAÇÃO DE CURSOS #
# ============================================= #
@cursos_bp.route('/cursos')
def pagina_cursos():
    """Lista os cursos cadastrados com suporte a busca (ID ou nome) e paginação."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))

    total_registros = contar_registros(TABELA, busca=busca)
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    # Redireciona caso o número da página na URL esteja fora dos limites válidos
    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('cursos.pagina_cursos', page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('cursos.pagina_cursos', page=total_paginas, busca=busca))

    offset = (page - 1) * PER_PAGE

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if busca:
        if busca.isdigit():
            # Busca exata pelo ID do curso
            query = """
                SELECT c.* 
                FROM cursos c 
                WHERE c.id_curso = %s
            """
            cursor.execute(query, (busca,))
        else:
            # Busca parcial pelo nome do curso com paginação
            query = """
                SELECT c.* FROM cursos c
                WHERE c.nome LIKE %s
                ORDER BY c.id_curso
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, ('%' + busca + '%', PER_PAGE, offset))
    else:
        # Listagem geral paginada
        query = """
            SELECT c.* 
            FROM cursos c 
            ORDER BY c.id_curso
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (PER_PAGE, offset))

    cursos = cursor.fetchall() 
    cursor.close()
    conn.close()

    return render_template('cursos.html', busca=busca, cursos=cursos, page=page, 
                            total_paginas=total_paginas)

# ============================== #
# ROTA 2: CADASTRO DE NOVO CURSO #
# ============================== #
@cursos_bp.route('/cursos/adicionar-curso', methods=['POST'])
def adicionar_curso():
    """Cadastra um novo curso validando o ENUM de tipo (Graduacao ou Pos-Graduacao)."""
    tipos_validos = ['Graduacao', 'Pos-Graduacao']

    nome = request.form['nome']
    ch_total = request.form['carga_horaria_total']
    tipo = request.form['tipo']

    if tipo not in tipos_validos:
        return "ERRO: tipo inválido", 400
    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO cursos (nome, ch_total, tipo) VALUES (%s, %s, %s)", 
                    (nome, ch_total, tipo))

    conn.commit()
    cursor.close()
    conn.close()

    flash("Curso cadastrado com sucesso!", "success")
    
    return redirect(url_for('cursos.pagina_cursos'))

# ========================= #
# ROTA 3: EXCLUSÃO DE CURSO #
# ========================= #
@cursos_bp.route('/cursos/excluir-curso/<int:id_curso>')
def excluir_curso(id_curso):
    """Remove um curso pelo ID."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM cursos WHERE id_curso = %s", (id_curso,))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Curso excluído com sucesso!", "success")
    return redirect(url_for('cursos.pagina_cursos'))

# ======================================== #
# ROTA 4: CARREGAR TELA DE EDIÇÃO DO CURSO #
# ======================================== #
@cursos_bp.route('/cursos/editar-curso/<int:id_curso>', methods=['GET'])
def editar_curso(id_curso):
    """Carrega o formulário de edição com os dados atuais do curso."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM cursos WHERE id_curso = %s", (id_curso,))
    curso = cursor.fetchone()

    cursor.close()
    conn.close()
    return render_template('editar_curso.html', curso=curso)

# ========================================== #
# ROTA 5: SALVAR ALTERAÇÕES DO CURSO EDITADO #
# ========================================== #
@cursos_bp.route('/cursos/editar-curso/<int:id_curso>/atualizar', methods=['POST'])
def atualizar_curso(id_curso):
    """Salva as alterações de nome, carga horária e tipo de um curso."""
    nome = request.form['nome']
    ch_total = request.form['carga_horaria_total']
    tipo = request.form['tipo']

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE cursos SET nome=%s, ch_total=%s, tipo=%s WHERE id_curso=%s", 
                   (nome, ch_total, tipo, id_curso))
    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Dados atualizados com sucesso!", "success")
    return redirect('/cursos')

# ====================================================================== #
# BLOCO 2: GESTÃO DA GRADE CURRICULAR DO CURSO (TABELA curso_disciplina) #
# ====================================================================== #
# ====================================================================== #
#                ROTA 6: CARREGAR TELA DE EDIÇÃO DE CURSO                #
# ====================================================================== #
@cursos_bp.route('/cursos/editar-disciplinas-curso/<int:id_curso>', methods=['GET'])
def editar_disciplinas_curso(id_curso):
    """Lista todas as disciplinas já vinculadas à grade de um curso específico."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))

    if busca:
        if busca.isdigit():
            total_registros = contar_registros('disciplinas', busca=busca, campo_busca="id_disc")
        else:
            total_registros = contar_registros('disciplinas', busca=busca, campo_busca="nome")
    else:
        total_registros = contar_registros('curso_disciplina', busca=id_curso, campo_busca="id_curso")

    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        page = 1
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('cursos.editar_disciplinas_curso', page=1, busca=busca, id_curso=id_curso))
    elif page > total_paginas: 
        page = total_paginas
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('cursos.editar_disciplinas_curso', page=total_paginas, busca=busca, id_curso=id_curso))

    offset = (page - 1) * PER_PAGE

    # Busca dados do curso para exibir no cabeçalho da página
    query = "SELECT nome, id_curso FROM cursos WHERE id_curso = %s"
    cursor.execute(query, (id_curso,))
    curso = cursor.fetchone()

    # Consulta as disciplinas vinculadas ao curso (obrigatórias aparecem primeiro)
    if busca:
        if busca.isdigit():
            query = """
                SELECT c.nome AS curso, d.nome AS disciplina, dc.obrigatoria, d.id_disc, c.id_curso
                FROM disciplinas d
                JOIN curso_disciplina dc ON d.id_disc = dc.id_disc
                JOIN cursos c ON c.id_curso = dc.id_curso
                WHERE d.id_disc LIKE %s AND dc.id_curso = %s
                ORDER BY dc.obrigatoria DESC, d.nome ASC
            """
            cursor.execute(query, (busca, id_curso))
        else:
            query = """
                SELECT c.nome AS curso, d.nome AS disciplina, dc.obrigatoria, d.id_disc, c.id_curso
                FROM disciplinas d
                JOIN curso_disciplina dc ON d.id_disc = dc.id_disc
                JOIN cursos c ON c.id_curso = dc.id_curso
                WHERE d.nome LIKE %s AND dc.id_curso = %s
                ORDER BY dc.obrigatoria DESC, d.nome ASC
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, ('%' + busca + '%', id_curso, PER_PAGE, offset))
    else:
        query = """
            SELECT c.nome AS curso, d.nome AS disciplina, dc.obrigatoria, d.id_disc, c.id_curso
            FROM disciplinas d
            JOIN curso_disciplina dc ON d.id_disc = dc.id_disc
            JOIN cursos c ON c.id_curso = dc.id_curso
            WHERE c.id_curso = %s
            ORDER BY dc.obrigatoria DESC, d.nome ASC
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (id_curso, PER_PAGE, offset))

    disciplinas_curso = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('editar_disciplinas_curso.html', disciplinas_curso=disciplinas_curso, 
                           curso=curso, page=page, total_paginas=total_paginas)


# =========================================================== #
# ROTA 7: ALTERNAR OBRIGATORIEDADE DE UMA DISCIPLINA NO CURSO #
# =========================================================== #
@cursos_bp.route("/curso/editar-disciplinas-curso/<int:id_curso>/editar-obrigatoriedade/<int:id_disc>/alternar")
def alternar_obrigatoriedade_disciplina(id_curso, id_disc):
    """Inverte o status booleano 'obrigatoria' (Obrigatória <-> Optativa) na grade do curso."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""UPDATE curso_disciplina 
                      SET obrigatoria = NOT obrigatoria 
                      WHERE id_curso = %s AND id_disc = %s""", 
                      (id_curso, id_disc))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Dados atualizados com sucesso!", "success")
    return redirect(url_for('cursos.editar_disciplinas_curso', id_curso=id_curso))

# ====================================== #
# ROTA 8: EXCLUIR DISCIPLINA DE UM CURSO #
# ====================================== #
@cursos_bp.route("/curso/editar-disciplinas-curso/<int:id_curso>/disciplina/<int:id_disc>/excluir")
def excluir_disciplina_curso(id_curso, id_disc):
    """Remove o vínculo entre uma disciplina e um curso (não apaga a disciplina do banco)."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM curso_disciplina WHERE id_curso = %s AND id_disc = %s", 
                   (id_curso, id_disc))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Disciplina excluida com sucesso!", "success")
    return redirect(url_for('cursos.editar_disciplinas_curso', id_curso=id_curso))

# ============================================================ #
# ROTA 8: CARREGAR A TELA DE EDIÇÃO DE DISCIPLINAS EM UM CURSO #
# ============================================================ #
@cursos_bp.route("/cursos/editar-disciplinas-curso/<int:id_curso>/adicionar-disciplina/")
def pagina_adicionar_disciplina_curso(id_curso):
    """Lista apenas as disciplinas que AINDA NÃO estão cadastradas na grade deste curso."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))

    # Conta quantas disciplinas disponíveis existem fora da grade atual do curso
    if busca:
        if busca.isdigit():
            query = """
                SELECT COUNT(*) AS total FROM disciplinas d
                WHERE NOT EXISTS (
                    SELECT 1 FROM curso_disciplina cd
                    WHERE cd.id_disc = d.id_disc AND cd.id_curso = %s
                ) 
                AND d.id_disc = %s
            """
            cursor.execute(query, (id_curso, busca))
        else: 
            query = "SELECT COUNT(*) AS total " \
            "FROM disciplinas d " \
            "WHERE NOT EXISTS (SELECT 1 " \
            "FROM curso_disciplina cd " \
            "WHERE cd.id_disc = d.id_disc AND cd.id_curso = %s) " \
            "AND d.nome LIKE %s;"
            cursor.execute(query, (id_curso, '%' + busca + '%',))
    else:
        query = "SELECT COUNT(*) AS total " \
        "FROM disciplinas d " \
        "WHERE NOT EXISTS (SELECT 1 " \
        "FROM curso_disciplina cd " \
        "WHERE cd.id_disc = d.id_disc AND cd.id_curso = %s);"
        cursor.execute(query, (id_curso,))

    total_registros = cursor.fetchone()['total']
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('cursos.pagina_adicionar_disciplina_curso', page=1, busca=busca, id_curso=id_curso))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('cursos.pagina_adicionar_disciplina_curso', page=total_paginas, busca=busca, id_curso=id_curso))

    offset = (page - 1) * PER_PAGE

    query = "SELECT nome, id_curso FROM cursos WHERE id_curso = %s"
    cursor.execute(query, (id_curso,))
    curso = cursor.fetchone()

    # Busca as disciplinas elegíveis aplicando filtro e paginação
    if busca:
        if busca.isdigit():    
            query = """
                SELECT d.id_disc, d.nome AS disciplina FROM disciplinas d
                WHERE NOT EXISTS (
                    SELECT 1 FROM curso_disciplina cd
                    WHERE cd.id_disc = d.id_disc AND cd.id_curso = %s
                ) 
                AND d.id_disc = %s
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, (id_curso, busca, PER_PAGE, offset))
        else:
            query = """
                SELECT d.id_disc, d.nome AS disciplina FROM disciplinas d
                WHERE NOT EXISTS (
                    SELECT 1 FROM curso_disciplina cd
                    WHERE cd.id_disc = d.id_disc AND cd.id_curso = %s
                ) 
                AND d.nome LIKE %s
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, (id_curso, '%' + busca + '%', PER_PAGE, offset))
    else:
        query = """
            SELECT d.id_disc, d.nome AS disciplina FROM disciplinas d
            WHERE NOT EXISTS (
                SELECT 1 FROM curso_disciplina cd
                WHERE cd.id_disc = d.id_disc AND cd.id_curso = %s
            )
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (id_curso, PER_PAGE, offset))
    
    disciplinas_adicionaveis = cursor.fetchall()

    conn.commit()
    cursor.close()
    conn.close()

    return render_template('adicionar_disciplinas_curso.html', 
                            disciplinas_adicionaveis=disciplinas_adicionaveis, page=page, 
                            total_paginas=total_paginas, curso=curso)


# ===================================== #
# ROTA 9: ADICIONAR DISCIPLINA AO CURSO #
# ===================================== #
@cursos_bp.route("/cursos/editar-disciplinas-curso/<int:id_curso>/adicionar-disciplina/<int:id_disc>", methods=['POST'])
def adicionar_disciplina_curso(id_curso, id_disc):
    """Vincula uma disciplina à grade do curso definindo se é obrigatória ou optativa."""
    conn = get_db_connection()
    cursor = conn.cursor()

    obrigatoria = request.form['obrigatoria']
    
    query = "INSERT INTO curso_disciplina (id_curso, id_disc, obrigatoria) " \
    "VALUES (%s, %s, %s)"
    
    cursor.execute(query, (id_curso, id_disc, obrigatoria))

    conn.commit()
    cursor.close()
    conn.close()

    flash("Disciplina adicionada com sucesso.", "success")

    return redirect(url_for('cursos.editar_disciplinas_curso', id_curso=id_curso))