import json
from datetime import datetime as dt

with open('results/personal_results.json', 'r') as f:
    data = json.load(f)

# print(data['emails'][0]['sender'])

def filter_emails(json_path, min_priority) -> list:
    with open(json_path, 'r') as f:
        data = json.load(f)
    res = []
    for i in data['emails']:
        if i['priority'] >= min_priority:
            res.append(i)
    return res

result = filter_emails('results/personal_results.json', 3)
print(result)
today = str(dt.now().date()).split('-')
print(today)
today.reverse()
temp = today[0]
today[0] = today[1]
today[1] = temp
print('/'.join(today))


def current_date() -> str:
    today = str(dt.now().date()).split('-')
    today.reverse()
    temp = today[0]
    today[0] = today[1]
    today[1] = temp
    return '/'.join(today)