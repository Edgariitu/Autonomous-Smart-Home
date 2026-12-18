"""Domain model for a simulated, local-first autonomous smart home."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from collections import deque
from datetime import datetime, timezone
from typing import Callable

# Structural Adapter: translate an incompatible legacy interface.
class LegacyLamp:
    def __init__(self):
        self.level = 0
    def set_level(self, level: int):
        self.level = level

class Switchable(ABC):
    @property
    @abstractmethod
    def is_on(self) -> bool: ...
    @abstractmethod
    def set_power(self, on: bool) -> None: ...

class LampAdapter(Switchable):
    def __init__(self, lamp: LegacyLamp):
        self._lamp = lamp
    @property
    def is_on(self):
        return self._lamp.level > 0
    def set_power(self, on):
        self._lamp.set_level(100 if on else 0)

class VirtualSwitch(Switchable):
    def __init__(self):
        self._on = False
    @property
    def is_on(self):
        return self._on
    def set_power(self, on):
        self._on = bool(on)

# Creational Factory Method: concrete creators choose the product.
class DeviceCreator(ABC):
    @abstractmethod
    def create(self) -> Switchable: ...
class LampCreator(DeviceCreator):
    def create(self):
        return LampAdapter(LegacyLamp())
class SwitchCreator(DeviceCreator):
    def create(self):
        return VirtualSwitch()

@dataclass(frozen=True)
class Reading:
    temperature: float = 22.0
    lux: int = 250
    motion: bool = False
    leak: bool = False
    def __post_init__(self):
        if isinstance(self.temperature, bool) or not isinstance(self.temperature, (int,float)) or not -20 <= self.temperature <= 60:
            raise ValueError("Temperature must be a number from -20 to 60 C.")
        if type(self.lux) is not int or not 0 <= self.lux <= 2000:
            raise ValueError("Light must be an integer from 0 to 2000 lux.")
        if type(self.motion) is not bool or type(self.leak) is not bool:
            raise ValueError("Motion and leak must be boolean values.")

# Behavioral Observer: subscribers are notified on reading updates.
class EventBus:
    def __init__(self):
        self._listeners: list[Callable[[Reading], None]] = []
    def subscribe(self, listener):
        self._listeners.append(listener)
    def publish(self, reading):
        for listener in tuple(self._listeners):
            listener(reading)

# Behavioral Strategy: each mode decides desired device states.
class Policy(ABC):
    @abstractmethod
    def decide(self, r: Reading) -> dict[str, bool]: ...

class HomePolicy(Policy):
    def decide(self, r):
        return {"light": r.motion and r.lux < 150, "fan": r.temperature >= 26, "alarm": False}

class AwayPolicy(Policy):
    def decide(self, r):
        return {"light": False, "fan": r.temperature >= 30, "alarm": r.motion}

class NightPolicy(Policy):
    def decide(self, r):
        return {"light": r.motion and r.lux < 50, "fan": r.temperature >= 28, "alarm": False}

# Behavioral Command: the operation is represented by an object.
@dataclass
class PowerCommand:
    receiver: Switchable
    desired: bool
    def execute(self):
        self.receiver.set_power(self.desired)

class AuditLog:
    def __init__(self):
        self._events = deque(maxlen=50)
    def add(self, message):
        self._events.appendleft({"time": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"), "message": message})
    def reading(self, r):
        self.add(f"Sensor update: {r.temperature:g} C, {r.lux} lx, motion={r.motion}, leak={r.leak}")
    def snapshot(self):
        return list(self._events)

# Structural Facade: single application-facing API.
class SmartHome:
    POLICIES = {"Home": HomePolicy, "Away": AwayPolicy, "Night": NightPolicy}
    def __init__(self, creators=None):
        if creators is None:
            creators = {
                "light": LampCreator(),
                "fan": SwitchCreator(),
                "alarm": SwitchCreator(),
                "valve": SwitchCreator()
            }
        self._devices = {name: creator.create() for name, creator in creators.items()}
        self._reading = Reading()
        self._mode = "Home"
        self._policy = HomePolicy()
        self._log = AuditLog()
        self._bus = EventBus()
        self._bus.subscribe(self._log.reading)
        self._bus.subscribe(self._automate)
        self._automate(self._reading)
        self._log.add("Controller initialized in Home mode.")
    def _apply(self, device, desired, reason):
        receiver = self._devices[device]
        if receiver.is_on != desired:
            PowerCommand(receiver, desired).execute()
            if device == "valve":
                state = "OPEN" if desired else "CLOSED"
            else:
                state = "ON" if desired else "OFF"
            self._log.add(f"{device.capitalize()} {state}: {reason}")
    def _automate(self, reading):
        desired = self._policy.decide(reading)
        # Leak protection always wins over comfort and manual actions.
        # Valve is simulated; True means OPEN.
        desired["valve"] = not reading.leak
        desired["alarm"] = desired["alarm"] or reading.leak
        for device, state in desired.items():
            reason = f"{self._mode} automation"
            if reading.leak and device in ("valve", "alarm"):
                reason = "leak protection"
            self._apply(device, state, reason)
    def update_sensors(self, data):
        if not isinstance(data, dict) or set(data) != {"temperature", "lux", "motion", "leak"}:
            raise ValueError("Provide temperature, lux, motion and leak.")
        r = Reading(**data)
        self._reading = r
        self._bus.publish(r)
        return self.snapshot()
    def set_mode(self, mode):
        if not isinstance(mode, str) or mode not in self.POLICIES:
            raise ValueError("Choose Home, Away or Night.")
        self._mode = mode
        self._policy = self.POLICIES[mode]()
        self._log.add(f"Mode changed to {mode}")
        self._automate(self._reading)
        return self.snapshot()
    def manual(self, device, on):
        if not isinstance(device,str) or device not in ("light","fan","alarm") or type(on) is not bool:
            raise ValueError("Invalid manual action. Valve is automation-only.")
        intrusion = self._mode == "Away" and self._reading.motion
        danger = self._reading.leak or intrusion
        if device == "alarm" and not on and danger:
            raise ValueError("Cannot silence an active leak or Away-mode intrusion alert.")
        self._apply(device, on, "manual control until next sensor update or mode change")
        return self.snapshot()
    def snapshot(self):
        return {"mode": self._mode, "sensors": asdict(self._reading),
                "devices": {name: device.is_on for name, device in self._devices.items()},
                "events": self._log.snapshot()}
