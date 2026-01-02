import firebase_admin
from firebase_admin import credentials, db
from twilio.rest import Client
import serial
import time

# ================== TWILIO CONFIG ==================
TWILIO_ACCOUNT_SID = 'YOUR_TWILIO_ACCOUNT_SID'
TWILIO_AUTH_TOKEN  = 'YOUR_TWILIO_AUTH_TOKEN'

TWILIO_FROM = 'TWILIO_FROM_NUMBER'
TWILIO_TO   = 'YOUR_PHONE_NUMBER'


LOW_BPM_THRESHOLD = 50
MAX_ALERTS = 5
ALERT_COOLDOWN = 30   # seconds
# ===================================================

client = Client(account_sid, auth_token)

# ---------- Firebase Initialization ----------
cred = credentials.Certificate(
    r'C:\Users\chith\PyCharmMiscProject\heartrate-ef43e-firebase-adminsdk-fbsvc-7e422cb9b4.json'
)

firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://heartrate-ef43e-default-rtdb.asia-southeast1.firebasedatabase.app/'
})

# ---------- Serial Configuration ----------
ser = serial.Serial(
    port='COM3',
    baudrate=9600,
    timeout=1
)

time.sleep(2)
ser.reset_input_buffer()

# ---------- Firebase Reference ----------
bpm_ref = db.reference('bpm/live')

print("Listening for FLOAT BPM data (Low BPM alerts enabled)...")

# ---------- Alert State ----------
alert_count = 0
last_alert_time = 0

# ---------- Main Loop ----------
while True:
    try:
        line = ser.readline().decode('utf-8', errors='ignore').strip()

        if not line:
            continue

        try:
            bpm = float(line)

            # Ignore invalid values
            if bpm <= 0 or bpm > 250:
                continue

            # Update Firebase
            bpm_ref.set({
                "value": round(bpm, 2),
                "timestamp": int(time.time())
            })

            print(f"BPM: {bpm:.2f}")

            # ---------- LOW BPM ALERT ----------
            now = time.time()

            if (
                bpm < LOW_BPM_THRESHOLD
                and alert_count < MAX_ALERTS
                and (now - last_alert_time) > ALERT_COOLDOWN
            ):
                client.messages.create(
                    body=f"⚠️ ALERT: Low heart rate detected ({bpm:.1f} BPM)",
                    from_=TWILIO_FROM,
                    to=TWILIO_TO
                )

                alert_count += 1
                last_alert_time = now

                print(f"🚨 SMS sent ({alert_count}/{MAX_ALERTS})")

        except ValueError:
            pass

    except KeyboardInterrupt:
        print("\nStopped by user")
        ser.close()
        break

    except Exception as e:
        print("Error:", e)




