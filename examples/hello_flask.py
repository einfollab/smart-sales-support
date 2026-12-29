from flask import Flask
from flask import render_template

app = Flask(__name__)


@app.route("/hello")
def hello():
    return "안녕하세요"


@app.route("/hi")
def hi():
    return render_template("hello.html", name="김영업")


app.run(port=5001)
