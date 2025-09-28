from flask import Flask, request, jsonify
import psycopg2
from datetime import datetime, timezone
import os
from dotenv import load_dotenv # Importa a biblioteca

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv() 

app = Flask(__name__)

# ==============================================================================
# 1. CONFIGURAÇÕES DO BANCO DE DADOS POSTGRESQL (Lidas do .env)
# ==============================================================================
# Usa os.environ.get() para ler as variáveis. O segundo argumento é um valor padrão (fallback)
DB_NAME = os.environ.get("POSTGRES_DB", "fallback_db")
DB_USER = os.environ.get("POSTGRES_USER", "fallback_user")
DB_PASS = os.environ.get("POSTGRES_PASSWORD", "fallback_pass")
DB_HOST = os.environ.get("POSTGRES_HOST", "localhost")
DB_PORT = os.environ.get("POSTGRES_PORT", "5432")

# ==============================================================================
# 2. FUNÇÃO DE CONEXÃO COM O BANCO DE DADOS
# ==============================================================================

def get_db_connection():
    """Tenta estabelecer e retornar uma conexão com o banco de dados."""
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
            host=DB_HOST,
            port=DB_PORT,
            connect_timeout=5 # Timeout de conexão em segundos
        )
        return conn
    except Exception as e:
        print(f"Erro ao conectar ao banco de dados PostgreSQL. Verifique as credenciais no .env. Erro: {e}")
        return None

# ==============================================================================
# 3. ENDPOINT DA API PARA RECEBER DADOS DO ESP32
# ==============================================================================

@app.route('/api/sensor_data', methods=['POST'])
def receive_sensor_data():
    """Recebe dados do ESP32 via HTTP POST e insere no PostgreSQL."""
    
    # 1. Checa o tipo de conteúdo
    if not request.is_json:
        return jsonify({"status": "error", "message": "O Content-Type deve ser 'application/json'"}), 415

    data = request.get_json()
    print(f"Dados recebidos do ESP32: {data}")

    # 2. Validação básica dos dados recebidos
    required_fields = ["id_sensor", "tempo_sem_toque_segundos"]
    for field in required_fields:
        if field not in data:
            return jsonify({"status": "error", "message": f"Campo obrigatório '{field}' ausente"}), 400

    id_sensor = data.get("id_sensor")
    tempo_sem_toque = data.get("tempo_sem_toque_segundos")
    
    # Data/hora do servidor para maior precisão
    timestamp_servidor = datetime.now(timezone.utc)

    conn = get_db_connection()
    if conn is None:
        # Erro 503 Service Unavailable indica que o servidor não consegue se conectar
        return jsonify({"status": "error", "message": "Falha na conexão com o banco de dados (503)"}), 503

    try:
        # 3. Execução da inserção no PostgreSQL
        cur = conn.cursor()
        
        insert_query = """
        INSERT INTO registro_toques (
            id_sensor, 
            tempo_sem_toque_segundos, 
            data_hora_registro
        ) 
        VALUES (%s, %s, %s);
        """
        
        cur.execute(insert_query, (id_sensor, tempo_sem_toque, timestamp_servidor))
        
        conn.commit() # Confirma a transação
        cur.close()

        print(f"Registro inserido com sucesso: Sensor {id_sensor}, Tempo: {tempo_sem_toque}s")
        return jsonify({"status": "success", "message": "Dados recebidos e salvos"}), 200

    except psycopg2.Error as e:
        conn.rollback() # Desfaz a transação em caso de erro
        print(f"Erro do PostgreSQL: {e}")
        return jsonify({"status": "error", "message": f"Erro ao inserir no BD: {e}"}), 500
        
    finally:
        conn.close()

# ==============================================================================
# 4. EXECUÇÃO DA APLICAÇÃO
# ==============================================================================

if __name__ == '__main__':
    # '0.0.0.0' permite que a API seja acessível de fora do localhost (necessário para o ESP32)
    # debug=True é ótimo para desenvolvimento, mas deve ser False em produção
    print(f"Tentando conectar ao banco de dados: {DB_NAME} em {DB_HOST}:{DB_PORT}")
    app.run(host='0.0.0.0', port=5000, debug=True)