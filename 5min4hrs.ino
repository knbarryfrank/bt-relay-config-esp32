// Basic sequence: R1 5min -> R2 4hr
const int R1_PIN = 25;
const int R2_PIN = 33;
const unsigned long R1_TIME = 5UL * 60UL * 1000UL;
const unsigned long R2_TIME = 4UL * 60UL * 60UL * 1000UL;

unsigned long r1Start = 0;
unsigned long r2Start = 0;

void setup() {
  pinMode(R1_PIN, OUTPUT);
  pinMode(R2_PIN, OUTPUT);
  digitalWrite(R1_PIN, HIGH);  // Start R1 ON
  r1Start = millis();
}

void loop() {
  unsigned long now = millis();

  if (now - r1Start >= R1_TIME) {
    digitalWrite(R1_PIN, LOW);  // Turn R1 OFF
    r2Start = now;
    digitalWrite(R2_PIN, HIGH);  // Turn R2 ON
  }

  if (now - r2Start >= R2_TIME) {
    digitalWrite(R2_PIN, LOW);  // Turn R2 OFF
  }
}
