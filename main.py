from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
import ezgmail as eg
from pydantic import BaseModel, Field
from typing import TypedDict
from dotenv import load_dotenv
import os 
from pathlib import Path
import json
import subprocess as sp
from datetime import datetime, timedelta
from gcsa.google_calendar import GoogleCalendar
from langchain.mcp import MCPAdapter
from langchain.agents import create_agent
import asyncio
from functools import partial

# schemas
class Email(BaseModel):
    """
    Evaluate, then classify the priority of the given raw email text. If the text implies multiple threads, only evaluate the most
    recent email within the thread.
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
                             a comment on google docs/slides/sheets, an invite to join a repo in github, or anything that is worth looking at, but not urgent.
                             
                             An email with a priority of 1 is one that is likely an automated message that contains information concerning ucsc, something
                             from the office of the registrar regarding withdrawal info, or a message related to/from handshake, or an alert from Public Affairs, or an alert/confirmation about a payment/receipt, a warning about github, or a confirmation 
                             for filling out a survey. Essentially, a low priority message that still may be worth looking at.
                             
                             An email with a priority of 0 is likely spam, an ad, a recurring message, something from talent aquisition,
                             an unimportant message, or a login code, or a verification email. A message that is useless and not worth even opening.
                            ''')
    reasoning: str = Field(description="Provide 1-2 sentences explaining why you provided the priority that you did to this email.")
    summary: str = Field(description=
                         '''
                         Create a short, 1 sentence summary of the contents in this email, that doesn't exceed 8 words. 
                         If the content can be translated into a task to perform, phrase the summary as a task. Make sure to mention
                         the organization concerning this summary, if possible. 
                         ''')
    task_name: str = Field(description=
                        '''
                        If and only if the contents of the provided email can be turned into a task, create a name for the task
                            that will be placed in a reminders app. 4 words maximum. Make sure to name the related organization, if possible.
                        ''')

class Emails(BaseModel):
    """A list of classified emails"""
    emails: list[Email] = Field(...)

class Reminders(BaseModel):
    """A list of incomplete reminders"""
    reminders: list[str] | None

class State(TypedDict):
    raw_school_emails: list | None
    raw_personal_emails: list | None
    school_emails: Emails | None
    personal_emails: Emails | None
    school_email_tasks: str | None
    personal_email_tasks: str | None
    unfinished_reminders: str | None
    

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
    llm = llm_model.with_structured_output(Emails)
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
    llm = llm_model.with_structured_output(Emails)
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

# returns a list of dicts that have the minimum request priority
def get_email_tasks(state:State, min_priority, item, state_return):
    data = state[item].model_dump()
    filtered_emails = []
    for i in data['emails']:
        if i['priority'] >= min_priority:
            filtered_emails.append(i)
    res = ""
    for i in filtered_emails:
        res += f'▪ {i['summary']}\n'
    return {f'{state_return}':res}



# mcp for reminders
# make sure to run uvx apple-mcp-reminders
async def read_create_reminders(state:State):
    stdio = MCPAdapter(
                        {
                            "mcpServers": {
                                "apple-reminders": {
                                "command": "uvx",
                                "args": ["apple-mcp-reminders"],
                                "env" : {
                                            "APPLE_REMINDERS_MCP_SAFETY_MODE" : "safe_manage"
                                    },
                                }
                            }
                        }
                    )
    tools = await stdio.list_tools()
    # for t in tools:
    #     print(f'{t.name}\n {t.args}\n==========\n')
    update_agent = create_agent(model=model, tools=tools)
    personal_data = state["personal_emails"].model_dump()['emails'] # should result in a list
    school_data = state['school_emails'].model_dump()['emails']

    # read task names and summaries
    filtered_personal_data = [(x['task_name'],x['summary']) for x in personal_data if x['priority'] >= 2]
    filtered_school_data = [(x['task_name'],x['summary']) for x in school_data if x['priority'] >= 2]

    # print(filtered_school_data)
    # print(filtered_personal_data)

    await update_agent.ainvoke(
        {
            'messages': [
                {
                    'role':'user',
                    'content': f'''
                    Given this list of tasks names and summaries from my email, add them to my reminders, with the task name as the title
                    and the summary as the notes. Keep the priority for all as None.
                    DATA: {filtered_personal_data + filtered_school_data}
                    '''
                }
            ]
        }
    )

    # find tasks in reminders
    read_agent = create_agent(model=model, response_format=Reminders, tools=tools)
    reminders = await read_agent.ainvoke(
            {
                'messages': [
                    {
                        'role':'user',
                        'content': f'''
                        Return the names of all my incomplete reminders as a list.
                        '''
                    }
                ]
            },
        )
    reminders_list = reminders['structured_response'].reminders
    result = ''
    for i in reminders_list:
        result += f'☐ {i}\n'
    return {'unfinished_reminders':result}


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


# print

def print_receipt(state:State):
    # printing emails
    date_format = '%m/%d/%Y'
    time_format = '%I:%M%p'
    today = datetime.today().date().strftime(format=date_format)
    curr_time = datetime.today().time().strftime(format=time_format)

    school_email_tasks = state['school_email_tasks']
    personal_email_tasks = state['personal_email_tasks']
    calendar = scan_calendar(credentials_path = 'json_files/personal_credentials.json', token_path='json_files/personal_calendar_token.pickle')
    reminders = state['unfinished_reminders']

    if personal_email_tasks == '':
        output = f"""
        {today} - {curr_time}
        Hi Kaush!\nHere is your rundown for today\n 
                        ========================
                        Schedule:
                        {calendar}\n
                        Tasks:
                        {reminders}
                        From your UCSC email:
                        {school_email_tasks}\n
                        Have a great day!"""
    elif school_email_tasks == '':
        output = f"""
        {today} - {curr_time}
        Hi Kaush!\nHere is your rundown for today\n 
                        ========================
                        Schedule:
                        {calendar}\n
                        Tasks:
                        {reminders}
                        From your personal email:
                        {personal_email_tasks}\n
                        Have a great day!"""
    elif calendar == '':
        output = f"""
        {today} - {curr_time}
        Hi Kaush!\nHere is your rundown for today\n 
                        ========================
                        Schedule:
                        {reminders}\n
                        From your UCSC email:
                        {school_email_tasks}
                        From your personal email:
                        {personal_email_tasks}\n
                        Have a great day!"""
    elif reminders == '':
        output = f"""
        {today} - {curr_time}
        Hi Kaush!\nHere is your rundown for today\n 
                    ========================
                    Schedule:
                    {calendar}\n
                    From your UCSC email:
                    {school_email_tasks}
                    From your personal email:
                    {personal_email_tasks}\n
                    Have a great day!"""
    else:
        output = f"""
        {today} - {curr_time}
        Hi Kaush!\nHere is your rundown for today\n 
                ========================
                Schedule:
                {calendar}\n
                Tasks:
                {reminders}
                From your UCSC email:
                {school_email_tasks}
                From your personal email:
                {personal_email_tasks}\n
                
                Have a great day!"""
    print(output)
    sp.run(["python3", "MXW01_Thermal-Printer-Tool/MXW01print.py", "-t", f"{output}", "-n", "Arial", "-z", "25", "-a", "left"])

    
graph_builder = StateGraph(State)
graph_builder.add_node("get_student_emails", get_student_emails)
graph_builder.add_node("get_personal_emails", get_personal_emails)
graph_builder.add_node("classify_student_emails", classify_student_emails)
graph_builder.add_node("classify_personal_emails", classify_personal_emails)
graph_builder.add_node("get_school_email_tasks", partial(get_email_tasks, min_priority=3, item='school_emails', state_return='school_email_tasks'))
graph_builder.add_node("get_personal_email_tasks", partial(get_email_tasks, min_priority=3, item='personal_emails', state_return='personal_email_tasks'))
graph_builder.add_node("read_create_reminders",read_create_reminders)
graph_builder.add_node("print_receipt", print_receipt)
graph_builder.add_node('dump_json', dump_json)

graph_builder.add_edge(START, "get_student_emails")
graph_builder.add_edge("get_student_emails", "get_personal_emails")
graph_builder.add_edge("get_personal_emails", "classify_student_emails")
graph_builder.add_edge("classify_student_emails", "classify_personal_emails")
graph_builder.add_edge("classify_personal_emails", "read_create_reminders")
graph_builder.add_edge("read_create_reminders", "get_school_email_tasks")
graph_builder.add_edge("get_school_email_tasks", "get_personal_email_tasks")
graph_builder.add_edge("get_personal_email_tasks", "print_receipt")
graph_builder.add_edge("print_receipt", "dump_json")
graph_builder.add_edge("dump_json", END)
graph = graph_builder.compile()

print('graph compiled')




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


async def main():
    await graph.ainvoke({})
    # print_receipt()

if __name__ == '__main__':
    asyncio.run(main())