# Example goals

```bash
python3 main.py --goal "verify balance adjustment events are processed end to end"
python3 main.py --scenario flawed-executor
```

The goal text is carried into the plan and evidence report; the generated
cases cover a valid INR event, a valid USD event, and an invalid-currency
event that must be rejected.
