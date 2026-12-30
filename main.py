import langgraph
from langchain.chat_models import init_chat_model
import ezgmail as eg
import json
from pydantic import BaseModel, Field
from typing import Optional, TypedDict

class Email(BaseModel):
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

class EmailDict(TypedDict):
    emails: Email = Field(description="Classify the list of emails into the provided schema")


