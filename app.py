from flask import Flask, render_template, request
import subprocess

app = Flask(__name__)

def talk_to_ai(prompt):
    # Run Ollama Llama3 model
    result = subprocess.run(
        ["ollama", "run", "llama3:8b"],
        input=prompt.encode(),
        capture_output=True
    )
    return result.stdout.decode()

@app.route("/", methods=["GET", "POST"])
def home():
    reply = ""
    if request.method == "POST":
        user_input = request.form["message"]
        reply = talk_to_ai(f"You are a shopkeeper. Bargain with this buyer:\n{user_input}")
    return render_template("index.html", reply=reply)

if __name__ == "__main__":
    app.run(debug=True)
