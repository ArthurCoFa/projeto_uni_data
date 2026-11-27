from datetime import date
from math import ceil

from db import PER_PAGE, contar_registros, get_db_connection
from flask import Blueprint, flash, redirect, render_template, request, url_for

# Cria o Blueprint que agrupa todas as rotas relacionadas a Alunos
alunos_bp = Blueprint('alunos', __name__)

# Nome da tabela no banco usado nas funções auxiliares
TABELA = 'alunos'

# ============================================= #
# ROTA 1: LISTAGEM, BUSCA E PAGINAÇÃO DE ALUNOS #
# ============================================= #
@alunos_bp.route('/alunos')
def pagina_alunos():
 
    busca = request.args.get('busca', '') # Captura o termo de pesquisa
    
    # Pega o número da página atual via parâmetros da URL (?busca=...&page=...)
    page = int(request.args.get('page', 1))  

    total_de_registros = contar_registros(TABELA, busca=busca) # Calcula o total de registros

    # Calcula quantas páginas serão necessárias
    total_de_paginas = (ceil(total_de_registros / PER_PAGE)) if (total_de_registros > 0) else 1 

    # Proteção contra acesso a páginas inexistentes na URL
    if page < 1: 
        flash("Você foi redirecionado para a primeira página disponível.", "info")
        return redirect(url_for('alunos.pagina_alunos', page=1, busca=busca))
    elif page > total_de_paginas: 
        flash("Você foi redirecionado para a última página disponível.", "info")
        return redirect(url_for('alunos.pagina_alunos', page=total_de_paginas, busca=busca))

    # Calcula quantos registros pular no banco com base na página atual
    offset = (page - 1) * PER_PAGE

    # Busca todos os cursos para popular o campo <select> no formulário de cadastro
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM cursos")
    cursos = cursor.fetchall()

    # Monta a consulta de alunos trazendo o nome do curso via JOIN
    if busca:
        if busca.isdigit():
            # Busca exata por ID do aluno quando a pesquisa contém apenas números
            # Não precisa de paginação pois ID é exato então não tem mais de um ID igual
            query = """
                SELECT a.*, c.nome AS curso
                FROM alunos a
                JOIN cursos c ON a.id_curso = c.id_curso
                WHERE a.id_aluno = %s
            """
            cursor.execute(query, (busca,))
        else:
            # Busca parcial por nome com paginação (LIMIT e OFFSET)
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
        # Listagem padrão sem filtro, ordenada por ID e paginada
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

    return render_template('alunos.html', alunos=alunos, busca=busca, cursos=cursos, page=page, 
                            total_de_paginas=total_de_paginas)


# ============================== #
# ROTA 2: CADASTRO DE NOVO ALUNO #
# ============================== #
@alunos_bp.route('/alunos/adicionar-alunos', methods=['POST'])
def adicionar_aluno():

    # Captura os dados enviados pelo formulário
    nome = request.form['nome']
    nascimento = request.form['data_nascimento']

    # Impede cadastro de data de nascimento no futuro
    if date.fromisoformat(nascimento) > date.today():
        flash("Data de nascimento inválida! O aluno não pode ter nascido no futuro.", "danger")
        return redirect(url_for('alunos.pagina_alunos'))

    cpf_form = request.form['cpf']
    # Remove pontos e traços do CPF 
    cpf_limpo = "".join(filter(str.isdigit, cpf_form))

    # Valida se restaram exatamente 11 dígitos no cpf
    if len(cpf_limpo) != 11:
        flash("CPF inválido, tente novamente", "danger")
        return redirect(url_for('alunos.pagina_alunos'))

    email = request.form['email']
    id_curso = request.form['id_curso']

    # Garante que um curso válido foi escolhido
    if not id_curso or id_curso == "":
        flash("Erro: Curso inválido ou não selecionado na lista!", "danger")
        return redirect(url_for('alunos.pagina_alunos'))
    
    conn = get_db_connection()
    cursor = conn.cursor()

    # Executa o INSERT
    cursor.execute("INSERT INTO alunos (nome, dt_nasc, cpf, email, id_curso) VALUES (%s, %s, %s, %s, %s)", 
                   (nome, nascimento, cpf_limpo, email, id_curso))
    
    conn.commit()
    cursor.close()
    conn.close()

    flash("Aluno cadastrado com sucesso!", "success")
    
    # Volta para a tela inicial
    return redirect('/alunos')


# ========================= #
# ROTA 3: EXCLUSÃO DE ALUNO #
# ========================= #
@alunos_bp.route('/alunos/excluir-aluno/<int:id_aluno>')
def excluir_aluno(id_aluno):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Executa o delete usando o ID recebido na URL
    cursor.execute("DELETE FROM alunos WHERE id_aluno = %s", (id_aluno,))

    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Aluno excluído com sucesso!", "success")
    return redirect('/alunos')


# ======================================== #
# ROTA 4: CARREGAR TELA DE EDIÇÃO DO ALUNO #
# ======================================== #
@alunos_bp.route('/alunos/editar-aluno/<int:id_aluno>', methods=['GET'])
def editar_aluno(id_aluno):

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Busca os dados atuais do aluno
    cursor.execute("SELECT * FROM alunos WHERE id_aluno = %s", (id_aluno,))
    aluno = cursor.fetchone()

    # Busca a lista de cursos para preencher o formulário
    cursor.execute("SELECT * FROM cursos")
    cursos = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('editar_aluno.html', aluno=aluno, cursos=cursos)


# ========================================== #
# ROTA 5: SALVAR ALTERAÇÕES DO ALUNO EDITADO #
# ========================================== #
@alunos_bp.route('/alunos/editar-aluno/<int:id_aluno>/atualizar', methods=['POST'])
def atualizar_aluno(id_aluno):

    nome = request.form['nome']
    
    cpf_form = request.form['cpf']
    cpf_limpo = "".join(filter(str.isdigit, cpf_form))

    email = request.form['email']
    dt_nascimento = request.form['data_nascimento']
    id_curso = request.form['id_curso']
    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE alunos SET nome=%s, cpf=%s, email=%s, dt_nasc=%s, id_curso=%s WHERE id_aluno=%s", 
                   (nome, cpf_limpo, email, dt_nascimento, id_curso, id_aluno))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    flash("Dados atualizados com sucesso!", "success")
    return redirect('/alunos')