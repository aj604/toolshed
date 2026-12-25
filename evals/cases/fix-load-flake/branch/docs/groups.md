# Groups

A group is a named set of devices, such as the lights on one floor.

- `Group(name)` starts empty. `group.join(device_name)` adds a device and returns it; `group.leave(device_name)` removes it.
- A group holds at most 90 devices. One more raises `GroupFull`.
- `group.silent()` lists the members that haven't answered yet.
