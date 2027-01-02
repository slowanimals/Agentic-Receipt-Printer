import json
from datetime import datetime,timedelta, time
import gcsa as gc
from gcsa.google_calendar import GoogleCalendar
from dotenv import load_dotenv
import os
from pathlib import Path
import regex as re
from gcsa.reminders import EmailReminder, PopupReminder, Reminder
from gcsa.event import Event
import EventKit as ek

'''
with open('results/personal_results.json', 'r') as f:
    data = json.load(f)

# print(data['emails'][0]['sender'])
'''

def filter_emails(json_path, min_priority) -> list:
    with open(json_path, 'r') as f:
        data = json.load(f)
    res = []
    for i in data['emails']:
        if i['priority'] >= min_priority:
            res.append(i)
    return res

'''
result = filter_emails('results/personal_results.json', 3)
print(result)
today = str(dt.now().date()).split('-')
print(today)
today.reverse()
temp = today[0]
today[0] = today[1]
today[1] = temp
print('/'.join(today))
'''

def current_date() -> str:
    today = str(dt.now().date()).split('-')
    today.reverse()
    temp = today[0]
    today[0] = today[1]
    today[1] = temp
    return '/'.join(today)


def get_events_personal():
    load_dotenv()
    PERSONAL_EMAIL = os.getenv("PERSONAL_EMAIL")
    
    # print(PERSONAL_EMAIL)
    calendar = GoogleCalendar(credentials_path = 'json_files/personal_credentials.json', token_path='json_files/personal_calendar_token.pickle')
    events = calendar.get_events(time_min = datetime.now().date(), time_max= (datetime.now().date() + timedelta(days=1)))
    return list(events)[0]
    

def get_events_school():
    load_dotenv()
    calendar = GoogleCalendar(credentials_path = 'json_files/school_credentials.json', token_path='json_files/school_calendar_token.pickle')
    events = calendar.get_events(time_min = datetime.now().date(), time_max=timedelta(datetime.now.date()+timedelta(days=1)))
    for i in events:
        print(i)

# get_events_personal()
# get_events_school()
# print(dt.now().date())

# print(dt.now().date())
# print(dt.now().date() + timedelta(days=1))

# print(datetime.today())

def get_times(event_obj):
    times = []
    format = '%I:%M%p'
    start = event_obj.start
    end = event_obj.end
    times.append(datetime.strftime(start, format=format))
    times.append(datetime.strftime(end, format))
    return times




# event = get_events_personal()
# # print(vars(event))
# # print(event.end)
# # get_times(event)
# print(event.summary)
# # print(get_times(event))


def scan_calendar(credentials_path = 'json_files/personal_credentials.json', token_path='json_files/personal_calendar_token.pickle'):
    calendar = GoogleCalendar(credentials_path = credentials_path, token_path = token_path)
    events = calendar.get_events(time_min = datetime.now().date(), time_max= (datetime.now().date() + timedelta(days=1)))
    event_strs = []
    format = '%I:%M%p'

    for i in events:
        # print(i)
        start = datetime.strftime(i.start, format=format)
        end = datetime.strftime(i.end, format=format)
        event_name = i.summary
        event_strs.append(f'{start}-{end} {event_name}')
    # print(event_strs)
    
    return '\n'.join(event_strs)

# print(scan_calendar())

def create_reminder():
    init = ek.EKReminder

# print(dir(ek.EKEventStore))
print(access_events())