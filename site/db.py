# Importação da biblioteca oficial do python para conexão ao banco de dados MySQL
import mysql.connector

# Define quantidade de itens por página na listagem das telas
PER_PAGE = 5

# Abre uma nova conexão com o servidor MySQL local apontando para o banco de dados "uni_data"
def get_db_connection():
    """Cria e retorna uma nova conexão com o banco de dados uni_data."""
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="arthur", # Sua Senha do Banco
        database="uni_data"
    )

def contar_registros(tabela, busca=None, campo_busca='nome'):
    """
    Função que conta o total de registros (itens) de uma tabela (com ou sem filtro de busca)
    Usada pelos blueprints para calcular o total de páginas na paginação.
    """

    conn = get_db_connection()
    # dictionary=True faz o resultado voltar como dicionário {'coluna': valor}
    cursor = conn.cursor(dictionary=True)

    if busca:
        # Se o termo digitado contiver apenas números (ex: ID, CPF), busca exata
        if str(busca).isdigit():
            query = f"SELECT COUNT(*) as total FROM {tabela} WHERE {campo_busca} LIKE %s"
            cursor.execute(query, (busca,))
        # Se contiver texto (ex: Nome), busca parcial (qualquer registro que contenha o trecho)
        else:
            query = f"SELECT COUNT(*) as total FROM {tabela} WHERE {campo_busca} LIKE %s"
            cursor.execute(query, ('%' + busca + '%',))
    else:
        # Sem filtro: conta todos os registros da tabela
        query = f"SELECT COUNT(*) as total FROM {tabela}"
        cursor.execute(query)

    resultado = cursor.fetchone()

    # Fecha o cursor e a conexão para não deixar processos abertos no MySQL
    cursor.close()
    conn.close()
    
    return resultado['total']
