from math import ceil

from db import PER_PAGE, contar_registros, get_db_connection
from flask import Blueprint, flash, redirect, render_template, request, url_for

# Cria o Blueprint que agrupa todas as rotas relacionadas a Professores
professores_bp = Blueprint('professores', __name__)

TABELA = 'professores'
 
# ================================================== #
# ROTA 1: LISTAGEM, BUSCA E PAGINAÇÃO DE PROFESSORES #
# ================================================== #
@professores_bp.route('/professores')
def pagina_professores():
    """Lista os professores cadastrados e exibe o curso que coordenam (se houver)."""
    busca = request.args.get('busca', '')
    page = int(request.args.get('page', 1))

    total_registros = contar_registros(TABELA, busca=busca)
    total_paginas = ceil(total_registros / PER_PAGE) if total_registros > 0 else 1

    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('professores.pagina_professores', page=1, busca=busca))
    elif page > total_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('professores.pagina_professores', page=total_paginas, busca=busca))

    offset = (page - 1) * PER_PAGE

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Busca todos os cursos para popular o <select> de coordenação no cadastro
    cursor.execute("SELECT * FROM cursos")
    cursos = cursor.fetchall()

    # Usa LEFT JOIN porque a maioria dos professores não coordena curso (id_curso_coord IS NULL)
    if busca:
        if busca.isdigit():
            query = """
                SELECT p.*, c.nome AS curso
                FROM professores p
                LEFT JOIN cursos c ON p.id_curso_coord = c.id_curso
                WHERE p.id_prof = %s
            """
            cursor.execute(query, (busca,))
        else:
            query = """
                SELECT p.*, c.nome AS curso
                FROM professores p
                LEFT JOIN cursos c ON p.id_curso_coord = c.id_curso
                WHERE p.nome LIKE %s
                ORDER BY p.id_prof
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, ('%' + busca + '%', PER_PAGE, offset))
    else:
        query = """
            SELECT p.*, c.nome AS curso
            FROM professores p
            LEFT JOIN cursos c ON p.id_curso_coord = c.id_curso
            ORDER BY p.id_prof
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, (PER_PAGE, offset))

    professores = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('professores.html', professores=professores, busca=busca, 
                           cursos=cursos, page=page, total_paginas=total_paginas)

# ================================== #
# ROTA 2: CADASTRO DE NOVO PROFESSOR #
# ================================== #
@professores_bp.route('/professores/adicionar-professor', methods=['POST'])
def adicionar_professor():
    """Valida CPF/titulação e insere um novo professor no banco."""
    nome = request.form['nome']
    titulacao = request.form['titulacao']
    # Deve bater exatamente com o ENUM('Mestre','Doutor','Pos-Doutor') definido no DDL
    titulacoes_validas = ['Mestre', 'Doutor', 'Pos-Doutor']

    cpf_form = request.form['cpf']
    cpf_limpo = "".join(filter(str.isdigit, cpf_form))
    email = request.form['email']
    id_curso_coord = request.form['id_curso_coord'] # Pega o valor do select

    if titulacao not in titulacoes_validas:
        return "Erro: titulação inválida", 400

    # Se a opção '0' (Nenhum curso) for selecionada no formulário, grava NULL no banco
    if id_curso_coord == '0':
        id_curso_coord = None

    if len(cpf_limpo) != 11:
        flash("CPF inválido, tente novamente", "danger")
        return redirect(url_for('professores.pagina_professores'))
    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO professores (nome, cpf, email, titulacao, id_curso_coord) " \
    "VALUES (%s, %s, %s, %s, %s)", (nome, cpf_limpo, email, titulacao, id_curso_coord))

    conn.commit()
    cursor.close()
    conn.close()

    flash("Professor cadastrado com sucesso!", "success")
    return redirect(url_for('professores.pagina_professores'))

# ============================= #
# ROTA 3: EXCLUSÃO DE PROFESSOR #
# ============================= #
@professores_bp.route('/professores/excluir-professor/<int:id_prof>')
def excluir_professor(id_prof):
    """Remove um professor pelo ID."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM professores WHERE id_prof = %s", (id_prof,))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Professor excluído com sucesso!", "success")
    return redirect(url_for('professores.pagina_professores'))

# ============================================ #
# ROTA 4: CARREGAR TELA DE EDIÇÃO DO PROFESSOR #
# ============================================ #
@professores_bp.route('/professores/editar-professor/<int:id_prof>', methods=['GET'])
def editar_professor(id_prof):
    """Carrega os dados atuais do professor e a lista de cursos para edição."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM professores WHERE id_prof = %s", (id_prof,))
    professor = cursor.fetchone()

    cursor.execute("SELECT * FROM cursos")
    cursos = cursor.fetchall()

    # Busca o nome do curso coordenado atualmente (caso exista)
    query = """
        SELECT c.nome AS curso
        FROM cursos c
        JOIN professores p ON p.id_curso_coord = c.id_curso
        WHERE p.id_prof = %s
    """
    cursor.execute(query, (id_prof,))
    resultado = cursor.fetchone()
    curso_coord = resultado['curso'] if resultado is not None else ""

    cursor.close()
    conn.close()
    return render_template('editar_professor.html', professor=professor, cursos=cursos, 
                            curso_coord=curso_coord)

# ============================================== #
# ROTA 5: SALVAR ALTERAÇÕES DO PROFESSOR EDITADO #
# ============================================== #
@professores_bp.route('/professores/atualizar-professor/<int:id_prof>', methods=['POST'])
def atualizar_professor(id_prof):
    """Salva as alterações cadastrais do professor no banco."""
    nome = request.form['nome']
    cpf_form = request.form['cpf']
    cpf_limpo = "".join(filter(str.isdigit, cpf_form))
    email = request.form['email']
    titulacao = request.form['titulacao']
    id_curso_coord = request.form['id_curso_coord']

    if id_curso_coord == '0':
        id_curso_coord = None
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE professores SET nome=%s, cpf=%s, email=%s, titulacao=%s, id_curso_coord=%s " \
                   "WHERE id_prof=%s", 
                   (nome, cpf_limpo, email, titulacao, id_curso_coord, id_prof))
    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Dados atualizados com sucesso!", "success")
    return redirect('/professores')