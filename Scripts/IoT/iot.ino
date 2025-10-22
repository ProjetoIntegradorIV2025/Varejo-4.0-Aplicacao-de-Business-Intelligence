// ==============================================================================
// 1. INCLUSÕES DE BIBLIOTECAS E VARIÁVEIS DE CONFIGURAÇÃO
// ==============================================================================
#include <ESP8266WiFi.h>

// Configurações de Rede Wi-Fi
const char* ssid = "REDE";         // **MUDE PARA O NOME DA SUA REDE**
const char* password = "SENHA";  // **MUDE PARA A SENHA DA SUA REDE**

// Pinos dos LEDs e do Sensor
const int LED_VERMELHO = 16;     // Pino para o LED Vermelho (Ex: GPIO 15)
const int LED_VERDE = 5;         // Pino para o LED Verde (Ex: GPIO 2)
const int FIM_DE_CURSO_PIN = 4;  // Pino para a chave Fim de Curso (Ex: GPIO 4)

// Criação do objeto servidor (usando a porta 80 - HTTP padrão)
WiFiServer server(80);  //Porta 80

// Variáveis de tempo para monitorar o tempo sem pressão
unsigned long lastPressTime = 0;
unsigned long logInterval = 1000;  // Intervalo de 1 segundo (1000ms) para logar o tempo
unsigned long lastLogTime = 0;

// Variável para evitar logs repetidos (debounce de software)
int lastChaveState = HIGH;

// ==============================================================================
// 2. FUNÇÃO SETUP
// ==============================================================================

void setup() {
  Serial.begin(115200);

  // Configuração dos pinos dos LEDs como SAÍDA
  pinMode(LED_VERMELHO, OUTPUT);
  pinMode(LED_VERDE, OUTPUT);

  // Configuração do pino da chave Fim de Curso como ENTRADA com PULLUP interno
  pinMode(FIM_DE_CURSO_PIN, INPUT_PULLUP);

  // O contador só deve começar a contar APÓS o setup.
  lastPressTime = millis();
  lastLogTime = millis();

  // --- 1. LÓGICA DE DEFINIÇÃO DO ESTADO INICIAL DOS LEDS ---
  // Verifica o estado da chave no momento do boot e define o LED de acordo.
  int estadoInicialChave = digitalRead(FIM_DE_CURSO_PIN);
  
  if (estadoInicialChave == LOW) {
    // Chave está pressionada (LOW) -> LED VERDE
    digitalWrite(LED_VERDE, HIGH);
    digitalWrite(LED_VERMELHO, LOW);
    Serial.println("Estado inicial: Chave Pressionada -> LED Verde Ligado.");
    
    // O lastChaveState precisa refletir o estado real
    lastChaveState = LOW; 
    
  } else {
    // Chave está solta (HIGH) -> LED VERMELHO
    digitalWrite(LED_VERMELHO, HIGH);
    digitalWrite(LED_VERDE, LOW);
    Serial.println("Estado inicial: Chave Solta -> LED Vermelho Ligado.");
    
    // O lastChaveState precisa refletir o estado real e o contador de tempo começa.
    lastChaveState = HIGH;
  }

  // --- LÓGICA DE CONEXÃO WI-FI ---
  Serial.println();
  Serial.println();
  Serial.print("Connecting to ");  //Mensagem apresentada no monitor serial
  Serial.println(ssid);            //Apresenta o nome da rede no monitor serial

  // Inicia a ligação na rede
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");  //Enquanto a ligação não for feita com sucesso é apresentada uma sucessão de “.” no monitor serial
  }

  Serial.println("");
  Serial.println("WiFi connected");  //Se a ligação é feita com sucesso é apresentada esta mensagem no monitor serial

  // --- INICIALIZAÇÃO DO SERVIDOR ---
  server.begin();                       //Comunicação com o servidor
  Serial.println("Servidor iniciado");  //É apresentado no monitor serial que o servidor foi iniciado

  // Impressão do endereço IP
  Serial.print("Use o seguinte URL para a comunicação: ");
  Serial.print("http://");
  Serial.print(WiFi.localIP());
  Serial.println("/");
}

// ==============================================================================
// 3. FUNÇÃO LOOP PRINCIPAL
// ==============================================================================

void loop() {
  // 1. Leitura do estado da chave fim de curso
  int estadoChave = digitalRead(FIM_DE_CURSO_PIN);

  // 2. Lógica de Transição e Contador

  // Detecta o momento exato em que a chave foi PRESSIONADA (HIGH -> LOW)
  if (estadoChave == LOW && lastChaveState == HIGH) {

    // ZERA O CONTADOR APENAS NA TRANSIÇÃO DE PRESSIONAMENTO
    unsigned long totalTime = millis() - lastPressTime;

    Serial.println("----------------------------------------");
    Serial.print("CHAVE PRESSIONADA! Tempo sem pressao antes: ");
    Serial.print(totalTime / 1000);  // Tempo total que ficou no Vermelho
    Serial.println(" segundos.");

    // LEDs: Verde ACESO, Vermelho APAGADO
    digitalWrite(LED_VERDE, HIGH);
    digitalWrite(LED_VERMELHO, LOW);

    Serial.println("Contagem parada.");
    Serial.println("----------------------------------------");

    // O CONTADOR lastPressTime *NÃO* é resetado aqui.
    // Ele será resetado apenas na soltura para marcar o início da nova contagem.

  }
  // Detecta o momento exato em que a chave foi SOLTA (LOW -> HIGH)
  else if (estadoChave == HIGH && lastChaveState == LOW) {

    // RESET DO CONTADOR: Marca o novo início da contagem (tempo sem pressão)
    lastPressTime = millis();
    lastLogTime = millis();

    // LEDs: Vermelho ACESO, Verde APAGADO
    digitalWrite(LED_VERMELHO, HIGH);
    digitalWrite(LED_VERDE, LOW);

    Serial.println("----------------------------------------");
    Serial.println("CHAVE SOLTA! Contador RESETADO e INICIADO.");
    Serial.println("Tempo comecará a contar a partir de 0s.");
    Serial.println("----------------------------------------");
  }

  // 3. Lógica de Log do Tempo (Chave Solta e Passiva)
  // Loga o tempo somente quando a chave NÃO ESTÁ pressionada e o intervalo passou.
  if (estadoChave == HIGH && (millis() - lastLogTime >= logInterval)) {

    unsigned long timeSinceLastPress = millis() - lastPressTime;

    Serial.print("Tempo sem pressao: ");
    Serial.print(timeSinceLastPress / 1000);  // Exibe em segundos
    Serial.println(" segundos.");

    lastLogTime = millis();  // Atualiza o último tempo de log
  }

  // 4. Atualiza o estado da chave para a próxima iteração
  lastChaveState = estadoChave;

  // Pequeno atraso para evitar leituras excessivas e instabilidade
  delay(50);
}