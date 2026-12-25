# Pantry

Stock service for a small warehouse. Python, standard library only.

- `scripts/suite.sh` runs every test against each stock backend. It takes about 25 minutes. Run it before opening a PR.
- A *hold* keeps stock aside for an open order. *Free* stock is what is on the shelf less what is held.
