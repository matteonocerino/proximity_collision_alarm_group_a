import time

try:
    import RPi.GPIO as GPIO
except (ImportError, RuntimeError):
    from mock import GPIO
from proximity_collision_alarm_error import ProximityCollisionAlarmError


class ProximityCollisionAlarm:
    TRIG_PIN = 7     # pin fisico (BOARD) collegato al trigger dell'HC-SR04
    ECHO_PIN = 11    # pin fisico (BOARD) collegato all'echo (con partitore)
    BUZZER_PIN = 15  # pin fisico (BOARD) collegato al buzzer
    BUTTON_PIN = 16  # pin fisico (BOARD) collegato al pulsante
    MIN_DISTANCE = 2.0
    MAX_DISTANCE = 400.0
    WATCHDOG = 0.05  # 50 ms

    def __init__(self):
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup(self.TRIG_PIN, GPIO.OUT)
        GPIO.output(self.TRIG_PIN, GPIO.LOW)
        GPIO.setup(self.ECHO_PIN, GPIO.IN)

        GPIO.setup(self.BUZZER_PIN, GPIO.OUT)
        GPIO.output(self.BUZZER_PIN, GPIO.LOW)
        self.alarm_on = False

        GPIO.setup(self.BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

    def get_distance(self) -> float:
        GPIO.output(self.TRIG_PIN, GPIO.LOW)
        time.sleep(0.06)  # 60 ms di assestamento

        GPIO.output(self.TRIG_PIN, GPIO.HIGH)
        time.sleep(0.00001)  # impulso da 10 µs
        GPIO.output(self.TRIG_PIN, GPIO.LOW)

        # attesa del fronte di salita
        deadline = time.time() + self.WATCHDOG
        while GPIO.input(self.ECHO_PIN) == GPIO.LOW:
            if time.time() > deadline:
                raise ProximityCollisionAlarmError("Echo rising edge timeout")
        pulse_start = time.time()

        # attesa del fronte di discesa
        deadline = pulse_start + self.WATCHDOG
        while GPIO.input(self.ECHO_PIN) == GPIO.HIGH:
            if time.time() > deadline:
                raise ProximityCollisionAlarmError("Echo falling edge timeout")
        pulse_end = time.time()

        distance = round((pulse_end - pulse_start) * 34300 / 2, 2)
        if not self.MIN_DISTANCE <= distance <= self.MAX_DISTANCE:
            raise ProximityCollisionAlarmError(f"Distance out of range: {distance} cm")
        return distance

    def set_buzzer(self, state: bool) -> None:
        if not isinstance(state, bool):
            raise ProximityCollisionAlarmError(f"Invalid buzzer state: {state!r}")
        GPIO.output(self.BUZZER_PIN, GPIO.HIGH if state else GPIO.LOW)
        self.alarm_on = state

    def update_alarm(self) -> None:
        distance = self.get_distance()
        if distance < 20.0:
            self.set_buzzer(True)
        else:
            self.set_buzzer(False)

    def stop_alarm(self) -> None:
        if GPIO.input(self.BUTTON_PIN) == GPIO.HIGH:
            self.set_buzzer(False)

    def cleanup(self) -> None:
        GPIO.output(self.BUZZER_PIN, GPIO.LOW)
        GPIO.cleanup()