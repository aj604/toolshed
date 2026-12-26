# Watering plan

    {
      "valves": {"V1": {"pulses": 3}, "V2": {"pulses": 2, "rest": 2, "guarded": true}},
      "inputs": [{"tick": 2, "close": "V2"}, {"tick": 5, "stop": "operator"}]
    }

- `pulses`: how many times the valve waters. Each pulse lasts `length` ticks (default 2), then the valve rests for `rest` ticks (default 1).
- `guarded`: the valve protects the pump, so the controller won't close it on request. Default false.
- `inputs`: what happens from outside. `close` asks for one valve to be closed, `stop` ends the run, `tank` reports the tank empty and ends the run.
