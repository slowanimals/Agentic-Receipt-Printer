from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
import ezgmail as eg
import json
from pydantic import BaseModel, Field
from typing import Optional, TypedDict
from dotenv import load_dotenv
import os 
from langchain_core.tools import tool
from pathlib import Path

# schemas
class SchoolEmail(BaseModel):
    """
    Evaluate, then classify the priority of the given raw email text. If the text implies multiple threads, only evaluate the most
    recent email within the thread.
    """
    sender: str = Field(description="Name of the sender of the email. Indicated by 'SENDER:...'")
    priority: int = Field(ge=0, le=3,
                             description= 
                            '''
                             The priority level of the email given, provided its contents. 
                             An email with a priority of 3 is one that contains or implies a time limit to perform an action, or 
                             is directly from a real human (implied in its phrasing and sender), or one concerning steps related to a job offer,
                             such as scheduling an interview or performing an assessment etc., or one concerning an assignment/deadline for a class,
                             or one concerning my job as a group tutor.
                             An email with a priority of 2 is one that is likely an automated, but important message. This could be a notification
                             about an event that is happening, a calendar invite, an update on a job application that is a rejection, a reminder
                             to fill out a survey for the Tech4Good lab, or anything is worth looking at, but not urgent.
                             An email with a priority of 1 is one that is likely an automated message that contains information concerning ucsc,
                             or an alert from handshake, or an alert about a payment.
                             An email with a priority of 0 is likely spam, an ad, a recurring message, an unimportant message, or a login code, 
                             or a verification email.
                            ''')
    reasoning: str = Field(description="Provide 1-2 sentences explaining why you provided the priority that you did to this email.")
    summary: str = Field(description=
                         '''
                         Create a 1 sentence summary of the contents in this email. 
                         If the content can be translated into a task to perform, phrase the summary as a task.
                         ''')

class PersonalEmail(BaseModel):
    """
    Evaluate, then classify the priority of the given raw email text. If the text implies multiple threads, only evaluate the most
    recent email within the thread.
    """
    sender: str = Field(description="Name of the sender of the email. Indicated by 'SENDER:...'")
    priority: int = Field(ge=0, le=3,
                             description= 
                            '''
                             The priority level of the email given, provided its contents. 
                             An email with a priority of 3 is one that contains or implies a time limit to perform an action, or 
                             is directly from a real human (implied in its phrasing and sender), or one concerning steps related to a job offer,
                             such as scheduling an interview or performing an assessment etc.
                             An email with a priority of 2 is one that is likely an automated, but important message. This could be a notification
                             about an event that is happening, a calendar invite, an update on a job application that is a rejection, or an
                             invite to join a repo in github.
                             An email with a priority of 1 is one that is likely an automated message that contains information concerning ucsc,
                             or an alert from handshake, or an alert about a payment/receipt.
                             An email with a priority of 0 is likely spam, an ad, a recurring message, an unimportant message, a login code, 
                             or a verification email, an automated thank you message, or a warning from github.
                            ''')
    reasoning: str = Field(description="Provide 1-2 sentences explaining why you provided the priority that you did to this email.")
    summary: str = Field(description=
                         '''
                         Create a 1 sentence summary of the contents in this email. 
                         If the content can be translated into a task to perform, phrase the summary as a task.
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
    


# functions (nodes)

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
    email_threads = eg.search('after:1d')
    for i in email_threads:
        recent_sender = (i.senders()[-1]).split(' <')[0] # get the most recent sender
        results.append(f'SENDER: {recent_sender} \n TEXT: {i.text}')
    # print(results)

    print(f'retrieved {len(results)} student emails')
    return {'raw_school_emails':results}

def get_personal_emails(state:State):
    eg.init(credentialsFile="json_files/personal_credentials.json", tokenFile="json_files/personal_token.json")
    results = []
    email_threads = eg.search('after:1d')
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
    emails = state.get('raw_school_emails') # should be a list in the format [(sender, text)]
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
        print('wrote school emails to file')
    with open(f'{folder}/personal_results.json', "w") as f:
        f.write(state["personal_emails"].model_dump_json(indent=4))
    print('wrote personal emails to file')
    print('complete')

    
    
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
result = graph.invoke({})

print('success')







