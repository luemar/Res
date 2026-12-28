
#!/usr/bin/python3
from gpiozero import MotionSensor
import logging
from signal import pause
from time import sleep
from picamera import PiCamera
from email.header import Header
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import smtplib, sys
from socket import gaierror
from signal import pause
from time import sleep
from pathlib import Path

logging.basicConfig(filename='/home/pi/mylog.log',filemode='w',level=logging.DEBUG,\
                    format='%(message)s:%(asctime)s')

PIR_PIN = 27

def task():
    print("motion")


pir = MotionSensor(PIR_PIN)
sleep(2)
print("pir object created")

pir.when_motion = task

pause()
