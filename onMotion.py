#!usr/bin/python3
from gpiozero import LED, MotionSensor
from datetime import datetime
import logging, smtplib, os, schedule, threading, signal
from picamera import PiCamera
from PIL import Image
from email.header import Header
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
#from pushbullet import Pushbullet
from socket import gaierror
from signal import pause
from time import sleep
from config import *

logging.basicConfig(filename='/home/pi/my_log.log',filemode='a',level=logging.INFO,\
                    format='%(message)s:%(asctime)s')

print('onMotion.py gestarted')
logging.info('onMotion.py started')

# PIR stabilization delay
print('Waiting 15 seconds for PIR to stabilize...')
logging.info('PIR stabilization: waiting 15 seconds')
sleep(10)
print('PIR ready')
logging.info('PIR ready')

print("A: creating PIR", flush=True)
pir = MotionSensor(PIR_PIN, pull_up=False)

print("B: creating relais", flush=True)
relais = LED(RELAIS_PIN)

print("C: creating led", flush=True)
led = LED(LED_PIN)

print("D: switching LED on", flush=True)
led.on()

def shutdown(signum, frame):
    logging.info(f"Shutdown signal received: {signum}")
    raise SystemExit

signal.signal(signal.SIGTERM, shutdown)  # systemctl stop
signal.signal(signal.SIGINT, shutdown)   # Ctrl+C

print("E: LED switched on", flush=True)

print("Camera system fully armed. Watching PIR and Raspberry Connect...", flush=True)
logging.info("Camera system armed and running loop")

#PUSHBULLET_API_KEY = "o.CZT6a02IxSwl42MOgnWNzX8qCadA9dRV"
#PHONE_NUMBER = "+41797438094"
#pushbullet = Pushbullet(PUSHBULLET_API_KEY)

def get_picture():
    cam = None

    try:
        print("Initializing camera...", flush=True)

        cam = PiCamera()
        sleep(2)

        logging.info("Switching relay on")
        relais.on()
        sleep(3)
        cam.shutter_speed = 40000 # 1/50 sec
        cam.exposure_mode = 'off'

        cam.capture(PATH_TO_PICTURE, resize=(640, 480))

        print("Photo captured", flush=True)
        logging.info("Photo captured")

    finally:
        if cam is not None:
            cam.close()

        relais.off()

    img = Image.open(PATH_TO_PICTURE)
    logging.info(f"Image size before rotation: {img.size}")

    img = img.rotate(90, expand=True)
    img.save(PATH_TO_PICTURE)

    logging.info("Foto gemacht")
    print("Foto aufgenommen", flush=True)

def send_email():
    mime=MIMEMultipart()
    mime['From']=FRM
    mime['To']=TO
    mime['Subject']=Header(SUBJ, 'utf-8')

    mime.attach(MIMEText(MSG, 'plain', 'utf-8'))
    f=open(PATH_TO_PICTURE, 'rb')
    img = MIMEImage(f.read())
    f.close()
    mime.attach(img)

    try:
        smtp=smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT)
        smtp.login(SMTP_USER, SMTP_PASSWORD)
        smtp.sendmail(FRM, TO, mime.as_string())
        print('email gesendet')
        logging.info('email sent')
        smtp.quit()
    except gaierror:
        logging.exception("email error")

#def send_sms():
    #try:
        #pushbullet.push_note("PIR Alert", "PIR Home Bonda aktiviert")
        #print('push notification sent')
        #logging.info("push notification sent")
    #except Exception as e:
        #logging.exception(f"pushbullet error: {e}")

#last_trigger_time = None
DEBOUNCE_SECONDS = 10

# --- State flags (thread-safe) ---
task_running = threading.Event()    # set while camera/email is executing
motion_active = threading.Event()  # set while PIR sees continuous motion
motion_active.set()                 # start ready-to-trigger

def task(source="PIR"):
    # Block if already executing OR still in same motion
    print(">>> TASK CALLED <<<", flush=True)
    logging.info(">>> TASK CALLED <<<")
    if task_running.is_set() or (source == "PIR" and not motion_active.is_set()):
        logging.info("Task skipped: Task executing or same motion event")
        return

    task_running.set()
    motion_active.clear()  # block re-trigger during this motion event

    now = datetime.now()
    logging.info(f"Task EXECUTING: source={source}, time={now}")

    try:
        get_picture()
        send_email()
        #send_sms()
    except Exception as e:
        logging.exception(f"Task execution error {e}")
    finally:
        task_running.clear()
        #motion_active.set()  # re-arm for next trigger (PIR or manual)

def on_no_motion():
    print(">>> PIR NO MOTION <<<", flush=True)
    motion_active.set()  # re-arm so the next motion event can trigger

pir.when_motion = task
pir.when_no_motion = on_no_motion   #this is the key addition
#schedule.every().day.at(SCHEDULED_TIME).do(task, source="SCHEDULED")
schedule.every().day.at(SCHEDULED_TIME).do(task, source="SCHEDULED")


print("PIR callbacks installed", flush=True)

try:
    while True:
        #print("PIR:", pir.value, pir.motion_detected, flush=True)
        logging.info(f"PIR: {pir.value}, motion: {pir.motion_detected}")
        
        schedule.run_pending()
        
        if os.path.exists(TRIGGER_FILE):
            print("Manual on_demand_foto detected",flush=True)
            logging.info("On_demand foto trigger detected")

            try:
                os.remove(TRIGGER_FILE)
            except OSError:
                pass

            task(source="REMOTE")

        sleep(1)

finally:
    led.off()
    relais.off()
    led.close()
    relais.close()

    logging.info("onMotion.py stopped")
    print("Stopped. LEDs and relais switched off.")
