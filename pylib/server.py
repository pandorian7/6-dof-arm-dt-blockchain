from flask import Flask, request

app = Flask(__name__)

def hadle_stream(data):
    base_join, join1, join2, join3, join4, right_claw, left_claw = data

@app.route('/', methods=['POST'])
def log_post():
    data = request.get_json()
    print(data, len(data))
    hadle_stream(data)
    return "OK", 200

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8000, debug=True)
