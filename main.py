from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
import ezgmail as eg
from pydantic import BaseModel, Field
from typing import Optional, TypedDict
from dotenv import load_dotenv
import os 
from pathlib import Path
import json
import subprocess as sp
from datetime import datetime, timedelta
from gcsa.google_calendar import GoogleCalendar

# schemas
class SchoolEmail(BaseModel):
    """
    Evaluate, then classify the priority of the given raw email text. If the text implies multiple threads, only evaluate the most
    recent email within the thread. An email from a real person should always be of the highest priority, and if it can't be turned
    into a task just make the task to respond to that person.
    """
    sender: str = Field(description="Name of the sender of the email. Indicated by 'SENDER:...'")
    priority: int = Field(ge=0, le=3,
                             description= 
                            '''
                             An email with a priority of 3 is one that contains or implies a time limit to perform an action,
                             is directly from a real human (implied in its phrasing and sender), concerning steps related to a job offer,
                             such as scheduling an interview or performing an assessment etc., concerning an assignment/deadline for a class,
                            concerning my job as a group tutor, or concerns the Newman Club. 
                             
                             An email with a priority of 2 is one that is likely an automated, but important message. This could be a notification
                             about an event that is happening, a calendar invite, an update on a job application that is a rejection, a reminder
                             to fill out a survey for the Tech4Good lab, a summary from ed discussion/piazza/canvas, an event at UCSC
                             a comment on google docs/slides/sheets, or anything that is worth looking at, but not urgent.
                             
                             An email with a priority of 1 is one that is likely an automated message that contains information concerning ucsc,
                             or an alert from handshake, or an alert about a payment, or a confirmation for filling out a survey.
                             
                             An email with a priority of 0 is likely spam, an ad, a recurring message, something from talent aquisition,
                             an unimportant message, or a login code, 
                             or a verification email.
                            ''')
    reasoning: str = Field(description="Provide 1-2 sentences explaining why you provided the priority that you did to this email.")
    summary: str = Field(description=
                         '''
                         Create a short, 1 sentence summary of the contents in this email, that doesn't exceed 12 words. 
                         If the content can be translated into a task to perform, phrase the summary as a task. Make sure to mention
                         the organization concerning this summary, if possible.
                         ''')

class PersonalEmail(BaseModel):
    """
    Evaluate, then classify the priority of the given raw email text. If the text implies multiple threads, only evaluate the most
    recent email within the thread. An email from a real person should always be of the highest priority, and if it can't be turned
    into a task just make the task to respond to that person.
    """
    sender: str = Field(description="Name of the sender of the email. Indicated by 'SENDER:...'")
    priority: int = Field(ge=0, le=3,
                             description= 
                            '''
                             An email with a priority of 3 is one that contains or implies a time limit to perform an action, 
                             is directly from a real human (implied in its phrasing and sender), one concerning steps related to a job offer,
                             such as scheduling an interview or performing an assessment etc, or a message concerning the Newman Club or the Tech4Good lab.
                             
                             An email with a priority of 2 is one that is likely an automated, but important message. This could be a notification
                             about an event that is happening, a calendar invite, an update on a job application that is a rejection, or an
                             invite to join a repo in github, or a comment on a google doc/sheet/slide, or information concerning ucsc. 
                             Essentially, a message that is important to look at, but not urgent.
                             
                             An email with a priority of 1 is one that is likely an automated message, an alert/confirmation about a payment/receipt, 
                             a warning about github, or a confirmation for filling out a survey. Essentially, a low priority message that still
                             may be worth looking at.
                             
                             An email with a priority of 0 is likely spam, an ad, a recurring message, an unimportant message, a login code, 
                             or a verification email, an automated message. Essentially, a message that is useless.
                            ''')
    reasoning: str = Field(description="Provide 1-2 sentences explaining why you provided the priority that you did to this email.")
    summary: str = Field(description=
                         '''
                         Create a short, 1 sentence summary of the contents in this email, that doesn't exceed 12 words. 
                         If the content can be translated into a task to perform, phrase the summary as a task.
                         Make sure to mention the organization concerning this summary, if possible.
                         ''')


class SchoolEmails(BaseModel):
    """A list of classified emails on my school account"""
    emails: list[SchoolEmail] = Field(...)

class PersonalEmails(BaseModel):
    """A list of classified emails on my personal account"""
    emails: list[PersonalEmail] = Field(...)



class State(TypedDict):
    raw_school_emails: list | None
    raw_personal_emails: list | None
    school_emails: SchoolEmails | None
    personal_emails: PersonalEmails | None
    


# langgraph functions
def init():
    load_dotenv()
    OPENAI_KEY = os.getenv("OPENAI_API_KEY")
    model = ChatOpenAI(model="gpt-6-luna", api_key=OPENAI_KEY)
    
    print('initialized model')
    return model

model = init()

def get_student_emails(state:State):
    eg.init(credentialsFile="json_files/school_credentials.json", tokenFile="json_files/school_token.json")
    results = []
    email_threads = eg.search('newer_than:1d')
    for i in email_threads:
        recent_sender = (i.senders()[-1]).split(' <')[0] # get the most recent sender
        results.append(f'SENDER: {recent_sender} \n TEXT: {i.text}')
    # print(results)

    print(f'retrieved {len(results)} student emails')
    return {'raw_school_emails':results}

def get_personal_emails(state:State):
    eg.init(credentialsFile="json_files/personal_credentials.json", tokenFile="json_files/personal_token.json")
    results = []
    email_threads = eg.search('newer_than:1d')
    for i in email_threads:
        recent_sender = (i.senders()[-1]).split(' <')[0] # get the most recent sender
        results.append(f'SENDER: {recent_sender} \n TEXT: {i.text}')
    # print(results)
    
    print(f'retrieved {len(results)} personal emails')
    return {'raw_personal_emails': results}

def classify_student_emails(state:State, llm_model=model):
    emails = state.get('raw_school_emails') # should be a list in the format [(sender, text)]
    llm = llm_model.with_structured_output(SchoolEmails)
    result = llm.invoke([
            {
                'role': 'system',
                'content': f"""
                    Classify these emails according to the given schema.
                    EMAILS: {emails}
                    """
            }
        ])
    
    print('classified student emails')
    return {'school_emails':result}

def classify_personal_emails(state:State, llm_model=model):
    emails = state.get('raw_personal_emails') # should be a list in the format [(sender, text)]
    llm = llm_model.with_structured_output(PersonalEmails)
    result = llm.invoke([
        {
            'role': 'system',
            'content': f"""
                Classify these emails according to the given schema.
                EMAILS: {emails}
                """
        }
    ])

    print('classified personal emails')
    return {'personal_emails':result}

def dump_json(state:State):

    state['personal_emails'].model_dump_json()
    ROOT = Path(__file__).resolve().parent
    folder = (f'{ROOT}/results')
    os.makedirs(folder, exist_ok=True)
    with open(f'{folder}/student_results.json', "w") as f:
        f.write(state["school_emails"].model_dump_json(indent=4))
        print('wrote school email results to file')
    with open(f'{folder}/personal_results.json', "w") as f:
        f.write(state["personal_emails"].model_dump_json(indent=4))
    print('wrote personal email results to file')

    
    
graph_builder = StateGraph(State)
graph_builder.add_node("get_student_emails", get_student_emails)
graph_builder.add_node("get_personal_emails", get_personal_emails)
graph_builder.add_node("classify_student_emails", classify_student_emails)
graph_builder.add_node("classify_personal_emails", classify_personal_emails)
graph_builder.add_node('dump_json', dump_json)

graph_builder.add_edge(START, "get_student_emails")
graph_builder.add_edge("get_student_emails", "get_personal_emails")
graph_builder.add_edge("get_personal_emails", "classify_student_emails")
graph_builder.add_edge("classify_student_emails", "classify_personal_emails")
graph_builder.add_edge("classify_personal_emails", "dump_json")
graph_builder.add_edge("dump_json", END)

graph = graph_builder.compile()
# result = graph.invoke({})

print('success')


# get calendar
def scan_calendar(credentials_path, token_path) -> str:
    calendar = GoogleCalendar(credentials_path = credentials_path, token_path = token_path)
    events = calendar.get_events(time_min = datetime.now().date(), time_max= (datetime.now().date() + timedelta(days=1)))
    # print(list(events))
    event_strs = []
    format = '%I:%M%p'

    for i in events:
        # print(i)
        start = datetime.strftime(i.start, format=format)
        end = datetime.strftime(i.end, format=format) # not using to save horizontal space
        event_name = i.summary
        event_strs.append(f'{start} {event_name}')
    
    return '\n'.join(event_strs)


# print

# returns a list of dicts that have the minimum request priority
def get_email_tasks(json_path, min_priority):
    with open(json_path, 'r') as f:
        data = json.load(f)
    filtered_emails = []
    for i in data['emails']:
        if i['priority'] >= min_priority:
            filtered_emails.append(i)
    res = ""
    for i in filtered_emails:
        res += f'▪ {i['summary']}\n'
    return res

# wrote this just to format dates as day/mo/year. 
def current_date() -> str:
    today = str(datetime.now().date()).split('-')
    today.reverse()
    temp = today[0]
    today[0] = today[1]
    today[1] = temp
    return '/'.join(today)

def print_receipt():
    # printing emails
    format = '%m/%d/%Y'
    today = datetime.today().date().strftime(format=format)
    student_email_tasks = get_email_tasks('results/student_results.json', 3)
    personal_email_tasks = get_email_tasks('results/personal_results.json', 3)
    calendar = scan_calendar(credentials_path = 'json_files/personal_credentials.json', token_path='json_files/personal_calendar_token.pickle')

    if personal_email_tasks == '':
        output = f"""Hi Kaush!\nHere is your rundown for {today}\n 
                        ========================
                        From your UCSC email:
                        {student_email_tasks}
                        Today's schedule:
                        {calendar}\n
                        Have a great day!"""
    elif student_email_tasks == '':
        output = f"""Hi Kaush!\nHere is your rundown for {today}\n 
                        ========================
                        From your personal email:
                        {personal_email_tasks}
                        Today's schedule:
                        {calendar}\n
                        Have a great day!"""
    elif calendar == '':
        output = f"""Hi Kaush!\nHere is your rundown for {today}\n 
                        ========================
                        From your UCSC email:
                        {student_email_tasks}
                        From your personal email:
                        {personal_email_tasks}\n
                        Have a great day!"""
    else:
        output = f"""Hi Kaush!\nHere is your rundown for {today}\n 
                ========================
                From your UCSC email:
                {student_email_tasks}
                From your personal email:
                {personal_email_tasks}
                Today's schedule:
                {calendar}\n
                Have a great day!"""
    print(output)
    sp.run(["python3", "MXW01_Thermal-Printer-Tool/MXW01print.py", "-t", f"{output}", "-n", "Arial", "-z", "25", "-a", "left"])

if __name__ == '__main__':
    # graph.invoke({})
    print_receipt()
    # scan_calendar(credentials_path = 'json_files/personal_credentials.json', token_path='json_files/personal_calendar_token.pickle')