import matlab.engine
import os
from time import sleep
from pathlib import Path
import threading
from flask import Flask
from flask_sock import Sock
import json

parent = Path(__file__).parent
os.chdir(parent.parent)

STEP_TIME = 0.1

class SharedState:
    def __init__(self, eng):
        self.eng = eng
        self._actual = None
        self._lock = threading.Lock()

    @property
    def actual(self):
        with self._lock:
            if self._actual is None:
                return [0] * 7
            return self._actual

    @actual.setter
    def actual(self, value):
        with self._lock:
            self._actual = value


def reader_thread(shared, stop_event, step_time):
    while not stop_event.is_set():
        try:
            shared.actual = shared.eng.workspace['actual']
        except Exception:
            shared.actual = None
        sleep(step_time)


def controller(shared, stop_event, step_time):

    app = Flask(__name__)
    sock = Sock(app)

    @sock.route('/data')
    def data_socket(ws):
        while not stop_event.is_set():
            value = shared.actual
            payload = list(value[0])
            ws.send(json.dumps(payload))
            
            # Receive and parse incoming data
            try:
                incoming = ws.receive(timeout=step_time)
                if incoming:
                    parsed = json.loads(incoming)
                    
                    # Convert to MATLAB string format [0 0 0 0] and assign to Assembly1/D
                    matlab_str = '[' + ' '.join(map(str, parsed)) + ']'
                    shared.eng.set_param('Assembly1/D', 'Value', matlab_str, nargout=0)
            except Exception:
                pass  # Timeout or connection issue

    app.run(host='0.0.0.0', port=5000)


print("Starting MATLAB engine...")
eng = matlab.engine.start_matlab()

print("Loading Simulink model...")
eng.load_system('Assembly1', nargout=0)

print("Loading Dashboard...")
eng.open_system('Assembly1/DashboardSubsystem', nargout=0)

print("Starting simulation...")
eng.set_param('Assembly1', 'SimulationCommand', 'start', nargout=0)

shared = SharedState(eng)
stop_event = threading.Event()

reader = threading.Thread(target=reader_thread, args=(shared, stop_event, STEP_TIME), daemon=True)

reader.start()

try:
    controller(shared, stop_event, STEP_TIME)
except KeyboardInterrupt:
    print("Stopping simulation...")
    stop_event.set()
    reader.join(timeout=1)
    eng.set_param('Assembly1', 'SimulationCommand', 'stop', nargout=0)
    eng.quit()