# Robotic Parking Garage Twin

ITAI 4371 capstone, Ethan Phan. **Question:** at 8 retrieval requests an hour, how many tire-lifting robots keep the wait near 10 minutes, and what happens when one fails?

| Fleet | Mean wait | Late (over 15 min) | Utilization |
|---|---|---|---|
| 1 | 40.5 min | 84% | 93% |
| 2 | 12.5 min | 22% | 62% |
| 3 | 10.1 min | 3% | 42% |

1,000 paired 4-hour evenings, `verification/replicate.py`.

- `demo/index.html` live simulation, open in a browser, no install
- `model/` AnyLogic model (baseline and one-robot fault), adapted from AnyLogic's "Measuring Length of Stay" example
- `asset/` `.usda` and `.blend` files plus the script that builds them
- `verification/` SimPy replication, and a check of the demo engine against it
- `slides/`, `docs/` talk and responsible AI note

## Limits
Demand and cycle times are assumptions. The lift is not a separate resource, drop-offs are not modeled, and nothing has been compared with a real garage. AnyLogic runs were unseeded. Claude was used as a coding and writing assistant.
