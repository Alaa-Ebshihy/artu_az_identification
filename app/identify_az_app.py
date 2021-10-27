from flask import Flask

app = Flask(__name__)

CONFIG_PATH = "/config/config.json"


@app.route('/identify_az', methods=['POST'])
def identify_az():
    pass
