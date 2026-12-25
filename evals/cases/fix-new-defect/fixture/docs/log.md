# Run log

One JSON object per line, in order. Every event has `seq` and `type`.

| Type | Fields | Written when |
|---|---|---|
| `run.started` | `valves` | The run begins and every valve is opened |
| `pulse.started` | `valve` | Water begins to flow |
| `pulse.ended` | `valve` | Water stops |
| `rest.started` | `valve` | The valve waits, still open |
| `rest.ended` | `valve`, `why` | The wait is over |
| `close.requested` | `id`, `valve` | An operator asks for one valve to be closed |
| `valve.closed` | `valve`, `pulses` | The valve is shut, and stays shut for the rest of the run |
| `stop.requested` | `by` | An operator ends the run |
| `tank.empty` | | The tank ran dry, which ends the run |
| `run.finished` | `reason`, `trigger` | The run is over. `trigger` is the `seq` of the event that ended it, or null when it ended by itself |

Every valve is closed by the time a run finishes.
