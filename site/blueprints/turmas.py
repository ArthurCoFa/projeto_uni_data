from math import ceil

from db import PER_PAGE, contar_registros, get_db_connection
from flask import Blueprint, flash, redirect, render_template, request, url_for

# Cria o Blueprint que agrupa todas as rotas relacionadas a Turmas
turmas_bp = Blueprint('turmas', __name__)

TABELA = 'turmas'

# ============================================= #
# ROTA 1: LISTAGEM, BUSCA E PAGINAÇÃO DE TURMAS #
# ============================================= #
@turmas_bp.route('/turmas')
def pagina_turmas():
    """Lista as turmas ofertadas trazendo os nomes da disciplina e do professor."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1)) 

    # Define o total de registros para o cálculo da paginação
    if busca:
        if busca.isdigit():
            total_registros = contar_registros(TABELA, busca=busca, campo_busca='id_turma')
        else:
            total_registros = contar_registros('disciplinas', busca=busca)
    else:
        total_registros = contar_registros(TABELA, busca=busca)

    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('turmas.pagina_turmas', page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('turmas.pagina_turmas', page=total_paginas, busca=busca))
        
    offset = (page - 1) * PER_PAGE          # Cálculo do pulo

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Carrega disciplinas e professores para popular os <select> do modal/formulário de cadastro
    cursor.execute("SELECT id_disc, nome FROM disciplinas")
    disciplinas = cursor.fetchall()

    cursor.execute("SELECT id_prof, nome FROM professores")
    professores = cursor.fetchall()

    # Consulta principal cruzando turmas com professores e disciplinas
    if busca:
        if busca.isdigit():
            # Busca exata pelo ID da turma
            query = """
                            SELECT t.id_turma, d.nome AS disciplina, p.nome AS professor,
                                   t.semestre, t.ano, t.capacidade
                            FROM turmas t
                            JOIN professores p ON p.id_prof = t.id_prof
                            JOIN disciplinas d ON d.id_disc = t.id_disc
                            WHERE t.id_turma = %s
                        """
            cursor.execute(query, (busca,))
        else:
            # Busca parcial pelo nome da disciplina ofertada na turma
            query = """
                SELECT t.id_turma, d.nome AS disciplina, p.nome AS professor,
                t.semestre, t.ano, t.capacidade
                FROM turmas t
                JOIN professores p ON p.id_prof = t.id_prof
                JOIN disciplinas d ON d.id_disc = t.id_disc
                WHERE d.nome LIKE %s
            """
            cursor.execute(query, ('%' + busca + '%',))
    else:
        # Listagem geral paginada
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
    
    return render_template('turmas.html', busca=busca, turmas=turmas, page=page, 
                           total_paginas=total_paginas, disciplinas=disciplinas, professores = professores)

# ============================== #
# ROTA 2: CADASTRO DE NOVA TURMA #
# ============================== #
@turmas_bp.route('/turmas/adicionar-turma', methods=['POST'])
def adicionar_turma():
    """Cria uma nova turma vinculando disciplina, professor, período e capacidade."""
    id_disc = request.form['id_disc']
    id_prof = request.form['id_prof']
    semestre = request.form['semestre']
    ano = request.form['ano']
    capacidade = request.form['capacidade']
    
    conn = get_db_connection()
    cursor = conn.cursor()

    # Executa o INSERT
    cursor.execute("INSERT INTO turmas(id_disc, id_prof, semestre, ano, capacidade) " \
        "VALUES (%s, %s, %s, %s, %s)", (id_disc, id_prof, semestre, ano, capacidade))
    
    conn.commit()
    cursor.close()
    conn.close()

    flash("Turma cadastrada com sucesso!", "success")
    return redirect(url_for('turmas.pagina_turmas'))

# ========================= #
# ROTA 3: EXCLUSÃO DE TURMA #
# ========================= #
@turmas_bp.route('/turmas/excluir-turma/<int:id_turma>')
def excluir_turma(id_turma):
    """Remove uma turma pelo ID (apaga também suas matrículas devido ao ON DELETE CASCADE)."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM turmas WHERE id_turma = %s", (id_turma,))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Disciplina excluída com sucesso!", "success")
    return redirect(url_for('turmas.pagina_turmas'))

# ======================================== #
# ROTA 4: CARREGAR TELA DE EDIÇÃO DA TURMA #
# ======================================== #
@turmas_bp.route('/turmas/editar-turma/<int:id_turma>', methods=['GET'])
def editar_turma(id_turma):
    """Carrega os dados atuais da turma e as listas de disciplinas/professores para edição."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id_disc, nome FROM disciplinas")
    disciplinas = cursor.fetchall()

    cursor.execute("SELECT id_prof, nome FROM professores")
    professores = cursor.fetchall()

    cursor.execute("SELECT * FROM turmas WHERE id_turma = %s", (id_turma,))
    turma = cursor.fetchone()

    cursor.close()
    conn.close()
    return render_template('editar_turma.html', turma=turma, disciplinas=disciplinas, 
                           professores = professores)

# ========================================== #
# ROTA 5: SALVAR ALTERAÇÕES DA TURMA EDITADA #
# ========================================== #
@turmas_bp.route('/turmas/atualizar_turma/<int:id_turma>', methods=['POST'])
def atualizar_disciplina(id_turma):
    """Atualiza disciplina, professor, semestre, ano e capacidade de uma turma."""
    id_disc = request.form['id_disc']
    id_prof = request.form['id_prof']
    semestre = request.form['semestre']
    ano = request.form['ano']
    capacidade = request.form['capacidade']
    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE turmas
        SET id_disc = %s, id_prof = %s, semestre = %s, ano = %s, capacidade = %s
        WHERE id_turma = %s
    """, 
    (id_disc, id_prof, semestre, ano, capacidade, id_turma))
    
    conn.commit()
    cursor.close()
    conn.close()

    flash("Turma atulualizada com sucesso!", "success")
    return redirect(url_for('turmas.pagina_turmas'))

