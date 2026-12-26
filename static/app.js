const $ = id => document.getElementById(id);
let state;
let busy = false;
let demoRunning = false;
let demoTimer;
let demoStep = 0;

// The Python controller makes all decisions. JavaScript displays its state.
async function api(action, body) {
    const options = {};
    if (body !== undefined) {
        options.method = "POST";
        options.headers = {"Content-Type": "application/json"};
        options.body = JSON.stringify(body);
    }
    const response = await fetch("/api/" + action, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed");
    return data;
}

const modeDescriptions = {
    Home: "Comfort and everyday automation",
    Away: "Security and energy-saving rules",
    Night: "Low-light comfort and quiet ventilation"
};

function renderHome(data) {
    const scene = $("home-scene");
    const devices = data.devices;
    scene.classList.toggle("night", data.mode === "Night");
    scene.classList.toggle("dark", data.sensors.lux < 50);
    scene.classList.toggle("light-on", devices.light);
    scene.classList.toggle("fan-on", devices.fan);
    scene.classList.toggle("alarm-on", devices.alarm);
    scene.classList.toggle("valve-open", devices.valve);
    scene.classList.toggle("leak-on", data.sensors.leak);
    scene.classList.toggle("motion-on", data.sensors.motion);

    $("scene-light").textContent = devices.light ? "Lighting on" : "Lighting off";
    $("scene-fan").textContent = devices.fan ? "Fan running" : "Fan off";
    $("scene-alarm").textContent = devices.alarm ? "Alarm active" : "Alarm off";
    $("scene-valve").textContent = devices.valve ? "Valve open" : "Valve closed";
    const active = [devices.light, devices.fan, devices.alarm].filter(Boolean).length;
    $("active-count").textContent = active + " of 3 powered devices active";
    $("scene-mode").textContent = data.mode + " mode";
}

function renderLog() {
    if (!state) return;
    const filter = $("log-filter").value;
    $("events").replaceChildren();
    for (const event of state.events) {
        const message = event.message;
        if (filter === "devices" && !/^(Light|Fan|Alarm|Valve) (ON|OFF|OPEN|CLOSED)/.test(message)) continue;
        if (filter === "sensors" && !message.startsWith("Sensor update")) continue;
        if (filter === "modes" && !message.startsWith("Mode changed")) continue;

        const row = document.createElement("div");
        row.className = "event";
        const time = document.createElement("time");
        time.textContent = event.time;
        const detail = document.createElement("span");
        detail.textContent = message;
        row.append(time, detail);
        $("events").append(row);
    }
    if (!$("events").children.length) {
        const empty = document.createElement("div");
        empty.className = "event empty";
        empty.textContent = "No matching events yet.";
        $("events").append(empty);
    }
}

function render(data) {
    state = data;
    const sensors = data.sensors;
    $("temp").textContent = sensors.temperature;
    $("lux").textContent = sensors.lux;
    $("motion").textContent = sensors.motion ? "Active" : "Clear";
    $("leak").textContent = sensors.leak ? "Detected" : "Clear";
    $("motion-note").textContent = sensors.motion ? "Presence detected" : "No motion";
    $("leak-note").textContent = sensors.leak ? "Safety override active" : "No leak detected";
    $("temp-meter").style.width = ((sensors.temperature + 20) / 80 * 100) + "%";
    $("lux-meter").style.width = (sensors.lux / 2000 * 100) + "%";
    $("mode-description").textContent = modeDescriptions[data.mode];

    for (const button of document.querySelectorAll("[data-mode]")) {
        const selected = button.dataset.mode === data.mode;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-pressed", selected);
    }

    for (const row of document.querySelectorAll("[data-device]")) {
        const device = row.dataset.device;
        const on = data.devices[device];
        row.classList.toggle("on", on);
        let label = on ? "ON" : "OFF";
        if (device === "valve") label = on ? "OPEN" : "CLOSED";
        row.querySelector(".device-status").textContent = label;
        const button = row.querySelector(".power");
        if (button) {
            button.textContent = on ? "Turn off" : "Turn on";
            button.setAttribute("aria-pressed", on);
        }
    }

    renderHome(data);
    renderLog();

    let alert = "";
    if (sensors.leak) {
        alert = "Leak detected — simulated valve closed and alarm activated.";
    } else if (data.mode === "Away" && sensors.motion) {
        alert = "Motion detected in Away mode — alarm activated.";
    }
    $("alert").textContent = alert;
}

async function change(action, body) {
    if (busy || !state) return false;
    busy = true;
    for (const button of document.querySelectorAll("button:not(#demo-button)")) {
        button.disabled = true;
    }
    try {
        render(await api(action, body));
        return true;
    } catch (error) {
        $("alert").textContent = error.message;
        return false;
    } finally {
        busy = false;
        for (const button of document.querySelectorAll("button:not(#demo-button)")) {
            button.disabled = false;
        }
    }
}

function values() {
    return {
        temperature: Number($("temperature").value),
        lux: Number($("lightlevel").value),
        motion: $("movement").checked,
        leak: $("water").checked
    };
}

function showValues() {
    $("tval").textContent = $("temperature").value + " °C";
    $("lval").textContent = $("lightlevel").value + " lux";
}

function setInputs(sensors) {
    $("temperature").value = sensors.temperature;
    $("lightlevel").value = sensors.lux;
    $("movement").checked = sensors.motion;
    $("water").checked = sensors.leak;
    showValues();
}

const scenarios = {
    dark: {temperature: 22, lux: 20, motion: true, leak: false},
    hot: {temperature: 31, lux: 300, motion: false, leak: false},
    leak: {temperature: 22, lux: 250, motion: false, leak: true},
    normal: {temperature: 22, lux: 250, motion: false, leak: false}
};

function highlightScenario(name) {
    for (const button of document.querySelectorAll("[data-case]")) {
        button.classList.toggle("active", button.dataset.case === name);
    }
}

async function runScenario(name) {
    setInputs(scenarios[name]);
    const success = await change("sensors", values());
    if (success) highlightScenario(name);
    return success;
}

// The optional demo sends ordinary sensor events; it never bypasses Flask.
const demo = [
    {mode: "Home", title: "1/6 · Home mode"},
    {scenario: "dark", title: "2/6 · Dark room"},
    {mode: "Away", title: "3/6 · Security alarm"},
    {scenario: "hot", title: "4/6 · Ventilation"},
    {scenario: "leak", title: "5/6 · Leak protection"},
    {scenario: "normal", title: "6/6 · Normal readings"}
];

function stopDemo(message = "Demo stopped") {
    if (!demoRunning) return;
    demoRunning = false;
    clearTimeout(demoTimer);
    $("demo-button").textContent = "▶︎ Start";
    $("demo-status").textContent = message;
    $("demo-button").setAttribute("aria-pressed", "false");
}

async function nextDemoStep() {
    if (!demoRunning) return;
    if (demoStep >= demo.length) {
        stopDemo("Demo complete");
        return;
    }
    const step = demo[demoStep];
    $("demo-status").textContent = step.title;
    $("demo-progress").style.width = ((demoStep + 1) / demo.length * 100) + "%";
    let success;
    if (step.mode) {
        success = await change("mode", {mode: step.mode});
    } else {
        success = await runScenario(step.scenario);
    }
    if (!demoRunning) return;
    if (!success) {
        stopDemo("Request failed — demo stopped");
        return;
    }
    demoStep += 1;
    demoTimer = setTimeout(nextDemoStep, 2500);
}

$("demo-button").onclick = () => {
    if (demoRunning) {
        stopDemo();
    } else if (!busy && state) {
        demoRunning = true;
        demoStep = 0;
        $("demo-button").textContent = "■︎ Stop";
        $("demo-button").setAttribute("aria-pressed", "true");
        nextDemoStep();
    }
};

function editInputs() {
    stopDemo("Manual input selected");
    highlightScenario("");
    showValues();
}

$("temperature").oninput = editInputs;
$("lightlevel").oninput = editInputs;
$("movement").onchange = editInputs;
$("water").onchange = editInputs;
$("log-filter").onchange = renderLog;
$("sensors").onsubmit = event => {
    event.preventDefault();
    stopDemo();
    highlightScenario("");
    change("sensors", values());
};

for (const button of document.querySelectorAll("[data-mode]")) {
    button.onclick = () => {
        stopDemo();
        change("mode", {mode: button.dataset.mode});
    };
}

for (const row of document.querySelectorAll("[data-device]")) {
    const button = row.querySelector(".power");
    if (button) {
        button.onclick = () => {
            stopDemo();
            const device = row.dataset.device;
            change("manual", {device: device, on: !state.devices[device]});
        };
    }
}

for (const button of document.querySelectorAll("[data-case]")) {
    button.onclick = () => {
        stopDemo();
        runScenario(button.dataset.case);
    };
}

api("state").then(data => {
    render(data);
    setInputs(data.sensors);
    for (const button of document.querySelectorAll(".power")) {
        button.disabled = false;
    }
}).catch(error => {
    $("alert").textContent = error.message;
});
