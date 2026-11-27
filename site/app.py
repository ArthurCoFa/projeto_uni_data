""" Objetivo do arquivo app.py: 
    Delega todo o trabalho pesado nesse arquivo relativamente simples;
    Importa as blueprints para rotas do site;
"""
### -- Importação das Bibliotecas -- ###
from blueprints.alunos import alunos_bp
from blueprints.cursos import cursos_bp
from blueprints.disciplinas import disciplinas_bp
from blueprints.matriculas import matriculas_bp
from blueprints.professores import professores_bp
from blueprints.turmas import turmas_bp
from flask import Flask, render_template

app = Flask(__name__) # Criação da aplicação Flask

app.secret_key = 'uma_chave_muito_secreta' 
# Flask exige essa chave para criptografia e permitir uso de mensagens de alerta flash()

app.register_blueprint(alunos_bp)
app.register_blueprint(professores_bp)
app.register_blueprint(cursos_bp)
app.register_blueprint(disciplinas_bp)
app.register_blueprint(turmas_bp)
app.register_blueprint(matriculas_bp)
# Registro das rotas do módulos na aplicação
# são feitas separadamente, pois se não fosse não seria possível enxergar as URLs dentro de blueprints/

# Rota página inicial (Raiz do site)
@app.route('/') 
def index():
    return render_template('index.html')
# Carrega como página inicial o arquivo "index.html" quando acessar o site http://localhost:5000/

# Garante que o servidor só ira rodar se rodar python app.py diretamente
if __name__ == '__main__':
    app.run(debug = True) # debug = True, serve para o servidor reiniciar sozinho com mudanças no código