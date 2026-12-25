# routebench

Benchmarks delivery-route planners against fixed scenarios. Each scenario is a TOML file in `scenarios/`;
`routebench.generate` turns it into orders and `routebench.score` grades a planner's routes.

    python3 -m unittest discover -s tests
