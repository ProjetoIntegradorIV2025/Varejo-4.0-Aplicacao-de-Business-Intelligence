// ==============================================================================
// 1. INCLUSÕES DE BIBLIOTECAS E VARIÁVEIS DE CONFIGURAÇÃO
// ==============================================================================
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h> 
#include "esp32-hal-ledc.h" 

// Configurações de Rede Wi-Fi
const char* ssid = "SEU_WIFI_SSID";
const char* password = "SUA_SENHA_WIFI";

// Configurações da API de Destino
const char* serverApiUrl = "http://SEU_IP_DO_SERVIDOR/api/sensor_data"; // URL da sua API

// Configurações dos Pinos (Ajustados conforme a nova necessidade)
const int touchPin = 4; // **GPIO 4** (D4) para o TTP223
const int ledRPin = 15; // **GPIO 15** (D15) - LED Vermelho
const int ledGPin = 2;  // **GPIO 2** (D2) - LED Verde (Conforme solicitado)
const int ledBPin = 5;  // **GPIO 5** (D5) - LED Azul (Conforme solicitado)

// Canais PWM para o ESP32 (0 a 15)
const int ledRChannel = 0;
const int ledGChannel = 1;
const int ledBChannel = 2;
const int freq = 5000;      // Frequência do PWM
const int resolution = 8;   // Resolução (8 bits = 0 a 255)

// Variáveis de Lógica do Sensor e Tempo
unsigned long lastTouchTime = 0;    // Último momento (em ms) que o sensor foi tocado.
const long batchInterval = 300000;  // Intervalo de envio dos dados em **milisegundos** (5 minutos = 300.000 ms)
unsigned long lastSentTime = 0;     // Último momento que o dado foi enviado.
int sensorId = 4001;                // ID fixo para este sensor/produto.

// ==============================================================================
// 2. FUNÇÕES AUXILIARES
// ==============================================================================

/**
 * @brief Controla as cores do LED RGB usando PWM (LED Comum de 4 pinos).
 * @param r Valor para Vermelho (0-255)
 * @param g Valor para Verde (0-255)
 * @param b Valor para Azul (0-255)
 */
void setLedColor(int r, int g, int b) {
    // Para LED de Ânodo Comum (Comum ligado ao VCC): 0 = LIGADO, 255 = DESLIGADO
    // Para LED de Cátodo Comum (Comum ligado ao GND): 255 = LIGADO, 0 = DESLIGADO
    
    // Assumindo LED de Cátodo Comum para o código ficar mais intuitivo (255=brilho máximo)
    // Se for ânodo comum, inverta o 255 e o 0.
    ledcWrite(ledRChannel, r);
    ledcWrite(ledGChannel, g);
    ledcWrite(ledBChannel, b);
}


/**
 * @brief Tenta fazer a conexão Wi-Fi.
 */
void setupWifi() {
    // ... (mesma função de conexão Wi-Fi do script anterior)
    Serial.print("Conectando-se a ");
    Serial.println(ssid);
    WiFi.begin(ssid, password);

    int maxAttempts = 30;
    while (WiFi.status() != WL_CONNECTED && maxAttempts-- > 0) {
        delay(500);
        Serial.print(".");
    }

    if (WiFi.status() == WL_CONNECTED) {
        Serial.println("\nWi-Fi conectado!");
        Serial.print("Endereço IP: ");
        Serial.println(WiFi.localIP());
    } else {
        Serial.println("\nFalha na conexão Wi-Fi. Certifique-se de que as credenciais estão corretas.");
    }
}

/**
 * @brief Envia os dados do sensor via HTTP POST para a API.
 * @param secondsWithoutTouch Tempo em segundos sem toque desde o último envio.
 */
void sendData(long secondsWithoutTouch) {
    // ... (mesma função de envio de dados do script anterior)
    if (WiFi.status() != WL_CONNECTED) {
        setupWifi(); 
        if (WiFi.status() != WL_CONNECTED) {
            Serial.println("Erro: Não há conexão Wi-Fi para enviar dados.");
            return;
        }
    }

    HTTPClient http;
    http.begin(serverApiUrl);
    http.addHeader("Content-Type", "application/json");

    StaticJsonDocument<200> doc;
    doc["id_sensor"] = sensorId;
    doc["tempo_sem_toque_segundos"] = secondsWithoutTouch;
    doc["data_hora_envio"] = String(time(nullptr)); 

    String jsonPayload;
    serializeJson(doc, jsonPayload);

    Serial.print("Enviando JSON: ");
    Serial.println(jsonPayload);

    int httpResponseCode = http.POST(jsonPayload);

    if (httpResponseCode > 0) {
        Serial.printf("[HTTP] Código de resposta: %d\n", httpResponseCode);
        String response = http.getString();
        Serial.println(response);
    } else {
        Serial.printf("[HTTP] Falha no envio! Código: %d - Erro: %s\n", httpResponseCode, http.errorToString(httpResponseCode).c_str());
    }

    http.end();
}

// ==============================================================================
// 3. SETUP E LOOP PRINCIPAL
// ==============================================================================

void setup() {
    Serial.begin(115200);

    // Configuração do PWM para o LED RGB
    // 1. Configurar o timer (frequência e resolução)
    ledcSetup(ledRChannel, freq, resolution);
    ledcSetup(ledGChannel, freq, resolution);
    ledcSetup(ledBChannel, freq, resolution);

    // 2. Anexar o pino ao canal
    ledcAttachPin(ledRPin, ledRChannel);
    ledcAttachPin(ledGPin, ledGChannel);
    ledcAttachPin(ledBPin, ledBChannel);

    // Configuração do sensor TTP223 (como entrada digital)
    pinMode(touchPin, INPUT);
    
    // Inicialização: Acende o LED Azul (0, 0, 255) para indicar status de inicialização
    setLedColor(0, 0, 255); 

    // Conecta ao Wi-Fi e sincroniza o tempo
    setupWifi();
    configTime(-3 * 3600, 0, "pool.ntp.org", "time.nist.gov");
    Serial.println("Tempo sincronizado.");
    
    // Define o tempo inicial de última interação e envio
    lastTouchTime = millis();
    lastSentTime = millis();
}

void loop() {
    // 1. LEITURA DO SENSOR E CONTROLE DO LED
    int touchValue = digitalRead(touchPin);

    if (touchValue == LOW) { // O TTP223 é ativo BAIXO (LOW) quando tocado/pressionado
        
        // A. Sensor Ativado (Tocando/Pressionado)
        setLedColor(0, 255, 0); // **VERDE** (R=0, G=255, B=0)
        lastTouchTime = millis(); // Reseta o contador de tempo sem toque

    } else {
        
        // B. Sensor Desativado (Livre/Sem Toque)
        setLedColor(255, 0, 0); // **VERMELHO** (R=255, G=0, B=0)

    }

    // 2. LÓGICA DE ENVIO EM LOTE (BATCHING)
    if (millis() - lastSentTime >= batchInterval) {
        
        // O cálculo do tempo sem toque é mantido, garantindo a lógica de mensuração
        unsigned long timeSinceLastTouch = millis() - lastTouchTime;
        
        long timeWithoutTouch_ms = (timeSinceLastTouch >= batchInterval) 
                                 ? batchInterval 
                                 : batchInterval - (lastTouchTime - (lastSentTime));
                                 
        long secondsWithoutTouch = timeWithoutTouch_ms / 1000;
        
        Serial.print("\n--- INÍCIO DO ENVIO DE LOTE ---");
        Serial.printf("\nTempo sem toque no último ciclo (s): %ld", secondsWithoutTouch);
        
        // Envia os dados
        sendData(secondsWithoutTouch);
        
        // Reseta o temporizador de envio
        lastSentTime = millis();
        
        Serial.println("\n--- FIM DO ENVIO DE LOTE ---\n");
    }

    delay(50); // Pequeno atraso para estabilidade
}