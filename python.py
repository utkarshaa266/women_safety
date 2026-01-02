from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import datetime

app = Flask(__name__)
CORS(app)

# ------------------ ML + CROWD LOGIC ------------------
def crowd_density(hour, day):
    if day in [5, 6]:  # Weekend
        return 80 if 10 <= hour <= 23 else 20
    else:
        return 60 if 9 <= hour <= 18 else 15

def safety_score(hour, crowd):
    risk = (100 - crowd) + (20 if hour >= 22 or hour <= 5 else 0)
    return max(0, min(100, 100 - risk))

# ------------------ BACKEND APIs ------------------
@app.route("/predict", methods=["POST"])
def predict():
    now = datetime.datetime.now()
    hour = now.hour
    day = now.weekday()
    crowd = crowd_density(hour, day)
    score = safety_score(hour, crowd)

    return jsonify({
        "safety_score": score,
        "crowd_density": crowd
    })

@app.route("/sos", methods=["POST"])
def sos():
    print("🚨 SOS RECEIVED:", request.json)
    return {"status": "SOS SENT"}

# ------------------ FRONTEND ------------------
@app.route("/")
def index():
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
<title>Women Safety Smart Route</title>
<meta name="viewport" content="width=device-width, initial-scale=1">

<style>
body { font-family: Arial; text-align: center; background: #f4f4f4; }
#map { height: 400px; width: 95%; margin: auto; border-radius: 10px; display:none; }
input, button {
  padding: 10px; margin: 6px; width: 90%;
  font-size: 15px; border-radius: 6px;
}
.safe { background: #28a745; color: white; border: none; }
.sos { background: red; color: white; border: none; }
.card { background:white; padding:15px; margin:10px; border-radius:10px; }
</style>
</head>

<body>

<h2>🚺 Women Safety – Smart Route System</h2>

<!-- LOGIN -->
<div class="card" id="loginBox">
  <h3>Login</h3>
  <input id="email" placeholder="Email">
  <input id="password" type="password" placeholder="Password">
  <button onclick="login()">Login</button>
  <button onclick="signup()">Sign Up</button>
</div>

<!-- MAIN APP -->
<div id="app" style="display:none">
  <div id="map"></div>
  <button class="safe" onclick="checkSafety()">Check Safety</button>
  <button class="sos" onclick="sendSOS()">🚨 SOS</button>
  <p id="output"></p>
</div>

<!-- Firebase -->
<script src="https://www.gstatic.com/firebasejs/8.10.0/firebase-app.js"></script>
<script src="https://www.gstatic.com/firebasejs/8.10.0/firebase-auth.js"></script>

<!-- Google Maps -->
<script src="https://maps.googleapis.com/maps/api/js?key=YOUR_GOOGLE_MAPS_API_KEY&libraries=visualization"></script>

<script>
// ---------------- FIREBASE CONFIG ----------------
const firebaseConfig = {
  apiKey: "YOUR_FIREBASE_API_KEY",
  authDomain: "YOUR_PROJECT.firebaseapp.com",
  projectId: "YOUR_PROJECT_ID",
};
firebase.initializeApp(firebaseConfig);
const auth = firebase.auth();

// LOGIN
function login(){
  auth.signInWithEmailAndPassword(email.value, password.value)
  .catch(e => alert(e.message));
}

// SIGNUP
function signup(){
  auth.createUserWithEmailAndPassword(email.value, password.value)
  .catch(e => alert(e.message));
}

// AUTH STATE
auth.onAuthStateChanged(user => {
  if(user){
    loginBox.style.display="none";
    app.style.display="block";
    initMap();
  }
});

// ---------------- MAP + FEATURES ----------------
let map, userPos = {};

function initMap() {
  map = new google.maps.Map(document.getElementById("map"), { zoom: 14 });
  document.getElementById("map").style.display="block";

  navigator.geolocation.watchPosition(pos => {
    userPos.lat = pos.coords.latitude;
    userPos.lng = pos.coords.longitude;
    map.setCenter(userPos);
    new google.maps.Marker({ position: userPos, map });
    loadHeatmap();
  });
}

function loadHeatmap(){
  const data = [
    {location: new google.maps.LatLng(userPos.lat+0.001,userPos.lng), weight:5},
    {location: new google.maps.LatLng(userPos.lat-0.001,userPos.lng), weight:3}
  ];
  new google.maps.visualization.HeatmapLayer({data,map});
}

async function checkSafety(){
  const res = await fetch("/predict",{method:"POST"});
  const d = await res.json();
  output.innerHTML =
   `Safety Score: <b>${d.safety_score}</b><br>
    Crowd Density: ${d.crowd_density}`;
}

async function sendSOS(){
  await fetch("/sos",{method:"POST"});
  alert("🚨 SOS SENT!");
}

// 🎤 VOICE SOS
const rec = new webkitSpeechRecognition();
rec.continuous = true;
rec.onresult = e => {
  const text = e.results[e.results.length-1][0].transcript.toLowerCase();
  if(text.includes("help")) sendSOS();
};
rec.start();
</script>
</body>
</html>
""")

# ------------------ RUN SERVER ------------------
if __name__ == "__main__":
    app.run(debug=True)

  