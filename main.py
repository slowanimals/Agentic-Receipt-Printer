import langgraph
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
import ezgmail as eg
import json
from pydantic import BaseModel, Field
from typing import Optional, TypedDict
from dotenv import load_dotenv
import os 

# schemas
class SchoolEmail(BaseModel):
    priority: int = Field(gt=0, le=3,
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
    priority: int = Field(gt=0, le=3,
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

class State(TypedDict):
    raw_school_emails: list
    raw_personal_emails: list
    school_emails: SchoolEmail = Field(...)
    personal_emails: PersonalEmail = Field(...)


# functions (nodes)

def init():
    load_dotenv()
    OPENAI_KEY = os.getenv("OPENAI_API_KEY")
    model = ChatOpenAI(model="gpt-6-luna", temperature = 0, api_key=OPENAI_KEY)
    return model

def get_student_emails(state:State):
    eg.init(credentialsFile="json_files/school_credentials.json", tokenFile="json_files/school_token.json")
    results = []
    email_threads = eg.search('after:1d')
    for i in email_threads:
        results.append((eg.summary(i).split(' -'), i.text))
    return {'raw_school_emails':results}

def get_personal_emails(state:State):
    eg.init(credentialsFile="json_files/personal_credentials.json", tokenFile="json_files/personal_token.json.json")
    results = []
    email_threads = eg.search('after:1d')
    for i in email_threads:
        results.append((i.senders, i.text))
    return {'raw_personal_emails': results}

def classify_student_emails(state:State):
    student_emails = state['raw_school_emails'] # should be a list in the format [(sender, text)]

