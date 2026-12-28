import pigpio
import time
import threading

PIN = 17

pi = pigpio.pi()

if not pi.connected:
    print("Cannot connect to pigpio daemon")
    quit()

events = []
lock = threading.Lock()
last_event_time = 0

def edge(gpio, level, tick):
    global last_event_time

    with lock:
        events.append((level, tick))
        last_event_time = time.monotonic()

pi.set_mode(PIN, pigpio.INPUT)

callback = pi.callback(PIN, pigpio.EITHER_EDGE, edge)

print("Press POWER once...")

try:
    while True:
        time.sleep(0.005)

        with lock:
            if not events or time.monotonic() - last_event_time < 0.02:
                continue

            data = events.copy()
            events.clear()

        if len(data) < 20 or data[0][0] != 0:
            continue

        print("\nIR transmission:")

        for i in range(1, len(data)):
            duration = pigpio.tickDiff(data[i-1][1], data[i][1])
            kind = "pulse" if data[i-1][0] == 0 else "space"
            print(f"{kind}: {duration}")

except KeyboardInterrupt:
    print("\nStopped")

finally:
    callback.cancel()
    pi.stop()
