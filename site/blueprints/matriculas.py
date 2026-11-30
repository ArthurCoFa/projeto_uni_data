from math import ceil

from db import PER_PAGE, contar_registros, get_db_connection
from flask import Blueprint, flash, redirect, render_template, request, url_for

# Cria o Blueprint que agrupa as rotas de Matrículas e lançamento de rendimento
matriculas_bp = Blueprint('matriculas', __name__)

TABELA = 'matriculas'
 
# ======================================= #
# BLOCO 1, ROTA 1: LISTAGEM DE MATRÍCULAS #
# ======================================= #
@matriculas_bp.route('/matriculas')
def pagina_matriculas():
    """Lista todas as matrículas cruzando dados de aluno, turma e disciplina."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))

    total_registros = contar_registros(TABELA, busca=busca, campo_busca='id_mat')
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('matriculas.pagina_matriculas', page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('matriculas.pagina_matriculas', page=total_paginas, busca=busca))
        
    offset = (page - 1) * PER_PAGE          # Cálculo do pulo

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if busca:
        if busca.isdigit():
            query = """
                SELECT m.id_mat, m.id_turma, m.id_aluno, m.dt_inscricao, m.nota,
                        m.frequencia, m.situacao, a.nome AS aluno, d.nome AS disciplina
                FROM matriculas m
                JOIN turmas t ON t.id_turma = m.id_turma
                JOIN alunos a ON a.id_aluno = m.id_aluno
                JOIN disciplinas d ON d.id_disc = t.id_disc
                WHERE m.id_mat = %s
                ORDER BY m.id_mat
            """
            cursor.execute(query, (busca,))
        else:
            query = """
                SELECT m.id_mat, m.id_turma, m.id_aluno, m.dt_inscricao, m.nota,
                    m.frequencia, m.situacao, a.nome AS aluno, d.nome AS disciplina
                FROM matriculas m
                JOIN turmas t ON t.id_turma = m.id_turma
                JOIN alunos a ON a.id_aluno = m.id_aluno
                JOIN disciplinas d ON d.id_disc = t.id_disc
                WHERE a.nome LIKE %s
                ORDER BY m.id_mat
            """
            cursor.execute(query, ('%' + busca + '%',))
    else:
        query = """
            SELECT m.id_mat, m.id_turma, m.id_aluno, m.dt_inscricao, m.nota,
                m.frequencia, m.situacao, a.nome AS aluno, d.nome AS disciplina
            FROM matriculas m
            JOIN turmas t ON t.id_turma = m.id_turma
            JOIN alunos a ON a.id_aluno = m.id_aluno
            JOIN disciplinas d ON d.id_disc = t.id_disc
            ORDER BY m.id_mat
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (PER_PAGE, offset))

    matriculas = cursor.fetchall() 
    cursor.close()
    conn.close()
    
    return render_template('matriculas.html', busca=busca, page=page, 
                           total_paginas=total_paginas, matriculas=matriculas)

# ============================================================================= #
# BLOCO 2: FLUXO DE NOVA MATRÍCULA (ETAPA 1: ALUNO -> ETAPA 2: TURMA -> SALVAR) #
# ============================================================================= #
# ============================================================================= #
#                       ROTA 2: PÁGINA DE ADIÇÃO DE ALUNO                       #
# ============================================================================= #
@matriculas_bp.route('/matriculas/adicionar-matricula/aluno')
def adicionar_aluno_matricula():
    """Etapa 1 da matrícula: lista os alunos para selecionar quem será matriculado."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))  
    
    total_registros = contar_registros('alunos', busca=busca)
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('matriculas.adicionar_aluno_matricula', page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('matriculas.adicionar_aluno_matricula', page=total_paginas, busca=busca))
        
    offset = (page - 1) * PER_PAGE
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if busca:
        if busca.isdigit():
            cursor.execute("""
                SELECT a.*, c.nome AS curso 
                FROM alunos a 
                JOIN cursos c ON a.id_curso = c.id_curso 
                WHERE a.id_aluno = %s""", (busca,))
        else:
            # Busca por Nome
            query = """
                SELECT a.*, c.nome AS curso
                FROM alunos a
                JOIN cursos c ON a.id_curso = c.id_curso
                WHERE a.nome LIKE %s
                ORDER BY a.id_aluno
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, ('%' + busca + '%', PER_PAGE, offset))
    else:
        # Traz todos
        query = """
            SELECT a.*, c.nome AS curso
            FROM alunos a
            JOIN cursos c ON a.id_curso = c.id_curso
            ORDER BY a.id_aluno
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (PER_PAGE, offset))

    alunos = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('adicionar_matricula.html', alunos=alunos, page=page, total_paginas=total_paginas)

# ================================= #
# ROTA 2: PÁGINA DE ADIÇÃO DE TURMA #
# ================================= #
@matriculas_bp.route('/matriculas/adicionar-matricula/aluno/<int:id_aluno>/turma')
def adicionar_turma_matricula(id_aluno):
    """Etapa 2 da matrícula: após escolher o aluno, lista as turmas disponíveis."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))  

    total_registros = contar_registros('turmas', busca=busca, campo_busca='id_turma')
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('matriculas.adicionar_turma_matricula', id_aluno=id_aluno, page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('matriculas.adicionar_turma_matricula', id_aluno=id_aluno, page=total_paginas, busca=busca)) 

    offset = (page - 1) * PER_PAGE

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id_disc, nome FROM disciplinas")
    disciplinas = cursor.fetchall()

    cursor.execute("SELECT id_prof, nome FROM professores")
    professores = cursor.fetchall()

    if busca:
        if busca.isdigit():
            cursor.execute("""
                SELECT t.id_turma, d.nome AS disciplina, p.nome AS professor,
                    t.semestre, t.ano, t.capacidade
                FROM turmas t
                JOIN professores p ON p.id_prof = t.id_prof
                JOIN disciplinas d ON d.id_disc = t.id_disc
                WHERE t.id_turma = %s
            """, (busca,))
        else:
            cursor.execute("""
                SELECT t.id_turma, d.nome AS disciplina, p.nome AS professor,
                    t.semestre, t.ano, t.capacidade
                FROM turmas t
                JOIN professores p ON p.id_prof = t.id_prof
                JOIN disciplinas d ON d.id_disc = t.id_disc
                WHERE d.nome LIKE %s
            """, ('%' + busca + '%',))
    else:
        query = """
            SELECT t.id_turma, d.nome AS disciplina, p.nome AS professor,
                t.semestre, t.ano, t.capacidade
            FROM turmas t
            JOIN professores p ON p.id_prof = t.id_prof
            JOIN disciplinas d ON d.id_disc = t.id_disc
            ORDER BY t.id_turma
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (PER_PAGE, offset))

    turmas = cursor.fetchall() 
    cursor.close()
    conn.close()
    
    # O segredo é que o render_template precisa enviar essa variável atualizada
    return render_template('adicionar_matricula_turma.html', busca=busca, turmas=turmas, page=page, 
                           total_paginas=total_paginas, disciplinas=disciplinas, 
                           professores = professores, id_aluno=id_aluno)

# =============================== #
# ROTA 3: EFETIVAÇÃO DA MATRÍCULA #
# =============================== #
@matriculas_bp.route('/matriculas/adicionar-matricula/aluno/<int:id_aluno>/turma/<int:id_turma>')
def adicionar_matricula_final(id_aluno, id_turma):
    """Etapa 3 da matrícula: efetiva a inscrição do aluno na turma selecionada."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Executa o INSERT
    cursor.execute("INSERT INTO matriculas(id_aluno, id_turma) " \
        "VALUES (%s, %s)", (id_aluno, id_turma))
    
    conn.commit()
    cursor.close()
    conn.close()

    flash("Matricula cadastrada com sucesso!", "success")
    
    # Volta para a tela inicial
    return redirect(url_for('matriculas.pagina_matriculas'))

# ========================= #
# ROTA 4: EXCLUIR MATRÍCULA #
# ========================= #
@matriculas_bp.route('/matriculas/excluir-matricula/<int:id_mat>')
def excluir_matricula(id_mat):
    """Remove uma matrícula pelo ID."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Executa o delete usando o ID recebido na URL
    cursor.execute("DELETE FROM matriculas WHERE id_mat = %s", (id_mat,))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Disciplina excluída com sucesso!", "success")
    return redirect(url_for('matriculas.pagina_matriculas'))

# ================================== #
# ROTA 5: PÁGINA DE EDITAR MATRÍCULA #
# ================================== #
@matriculas_bp.route('/matriculas/editar-matricula/<int:id_mat>')
def editar_matricula(id_mat):
    """Renderiza o formulário para lançar nota e frequência da matrícula."""
    
    return render_template('editar_matricula.html', id_mat=id_mat)

# ================================================== #
# ROTA 6: PÁGINA DE VALIDAÇÃO DA EDIÇÃO DA MATRÍCULA #
# ================================================== #
@matriculas_bp.route('/matriculas/editar-matricula/<int:id_mat>/rendimento', methods=['POST'])
def editar_matricula_final(id_mat):
    """Valida e atualiza a nota (0 a 10) e a frequência (%) do aluno na matrícula."""
    nota = float(request.form['nota'])
    
    if nota > 10 or nota < 0:
        flash("Erro: Nota inválida!", "danger")
        return redirect(url_for('matriculas.pagina_matriculas'))

    frequencia = request.form['frequencia']

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE matriculas SET nota = %s, frequencia = %s WHERE id_mat = %s", (nota, frequencia, id_mat))
    
    conn.commit()
    cursor.close()
    conn.close()

    flash("Matricula editada com sucesso!", "success")
    return redirect(url_for('matriculas.pagina_matriculas'))