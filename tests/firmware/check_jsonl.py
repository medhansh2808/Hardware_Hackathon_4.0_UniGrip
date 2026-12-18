import json, sys
n = bad = 0
for line in open(sys.argv[1]):
    n += 1
    try:
        o = json.loads(line)
        assert isinstance(o, dict) and "t" in o
    except Exception as e:
        bad += 1; print("BAD JSON LINE:", line.rstrip(), e)
print(f"jsonl check: {n} lines, {bad} invalid")
sys.exit(1 if bad or n == 0 else 0)
