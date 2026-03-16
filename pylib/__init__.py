# pylib.py
import queue
import threading
import requests
import json

send_queue = queue.Queue()

def worker():
    while True:
        data = send_queue.get()
        try:
            requests.post("http://localhost:8000", json=data)
        except Exception as e:
            print(e)

threading.Thread(target=worker, daemon=True).start()

def send(data):
    send_queue.put(data)  # return immediately