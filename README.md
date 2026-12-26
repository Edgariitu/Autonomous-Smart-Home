# Haven — Autonomous Smart Home Control System

**Students:** Barsegyan Edgar, Rustam Anwar  
**Group:** SIS-2408 CS  
**Instructor:** Баймуратов Олимжон Абдухакимович  
**IITU, 2026**

A local, event-driven academic simulation. No physical devices are connected.

## Run on macOS
Open Terminal in the extracted project folder (the folder containing app.py).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Stop with Ctrl+C.

## Windows PowerShell
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

## Tests

```bash
python -m unittest discover -s tests -v
```

21 test methods were passed in the development environment. The policy comparison contains 360 sampled combinations.

## Demo sequence

1. Start in Home mode and choose Dark room. Lighting turns on.
2. Choose Away while motion is detected. Lighting turns off and the alarm turns on.
3. Choose Hot room. At 31 °C, ventilation turns on in all modes.
4. Choose Leak. The simulated valve closes and alarm turns on.
5. Attempt to turn off the alarm. The server refuses the request.
6. Choose Normal and then Night. The alarm clears; in Night mode use the slider to compare 49 and 50 lux with motion enabled.
7. Turn lighting on manually. Submit a new normal reading; the automatic policy takes over.
8. Open Activity log to see the chronological reasons (newest first).

## Patterns and files

- **Factory Method:** DeviceCreator, LampCreator, SwitchCreator (home.py).
- **Adapter:** LampAdapter wraps LegacyLamp.
- **Facade:** SmartHome.
- **Observer:** EventBus and two subscribers.
- **Strategy:** Policy, HomePolicy, AwayPolicy, NightPolicy.
- **Command:** PowerCommand.
- **Refactoring:** baseline.py and test_refactoring_equivalence.
- **Flask:** app.py, templates/index.html, static/style.css, static/app.js.
- **Evidence:** tests/, test_results.txt, diagrams/.

The prototype stores data in memory and runs on loopback only. It has no authentication, real sensors, network device transport or hardware safety certification. Never expose it publicly or connect it to safety-critical equipment as-is.

## Browser evidence
dashboard.png, night_lighting.png, leak_scenario.png and mobile.png are actual Chromium captures from the working Flask application. A browser smoke test verified the leak scenario, normal recovery, Away mode, motion alert, and the mobile layout at a width of 390 px.

The purple dashboard uses plain HTML, CSS and JavaScript. In app.py each API
endpoint has its own short function; all automation is in home.py.

## Animated dashboard
- Live home view shows lighting, ventilation, alarm and valve states. The
  visualisation follows the state returned by Flask. A furnished apartment image
  and generated Haven brand mark are bundled as local assets; CSS animates warm
  lighting, airflow, water ripples and the alarm. No external image service is
  needed at runtime.
- Automatic demo sends six normal API requests at 2.5-second intervals.
  It runs only while the page is open; Stop or a manual action ends the demo.
- Activity log can be filtered by device changes, sensor updates or mode changes.
- CSS respects the browser's reduced-motion setting.

All 21 automated tests pass. Browser smoke checks covered the animated state
classes, alarm safety restriction, log filters, automated demo and mobile layout.
