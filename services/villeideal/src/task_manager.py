import datetime
import json
from google.cloud import tasks_v2
from google.protobuf import duration_pb2, timestamp_pb2
import os
from unidecode import unidecode



def task_manager(payload : dict, queue, location, dep_project, url, task_cf_invoker):
    """
    Create a task in the Cloud Task queue using environement variables and payload given in argument
    Args:
    payload (dict) : -payload constructed using project and dataset in the main function-

    """
    # cloud task client
    client= tasks_v2.CloudTasksClient()

    # set up queue variables 
    city=unidecode(payload["city"]).replace("'","")
    city=city.replace(" ","")
    task_delay_seconds=payload["task_delay_seconds"]
    department=payload["department"]

    date=datetime.datetime.now().date().strftime("%Y_%m_%d_%H_%M_%S")
    task_name=f'listing-city-notes-xxxx-{department}-{city}-{date}'
    

    # contruct the fully quelified queue name
    parent= client.queue_path(dep_project,location, queue)

    # construct the request body
    task ={
        "http_request":{
            "http_method": tasks_v2.HttpMethod.POST,
            "url":url,
            "oidc_token":{
                "service_account_email":task_cf_invoker,
                "audience":url

            }
        }
    }

    if payload is not None:
        if isinstance(payload, dict):
            # convert dict to json string
            payload=json.dumps(payload)
        bytes_payload=payload.encode()
        task["http_request"]["body"]=bytes_payload

    if task_delay_seconds is not None:
        nextdate=datetime.datetime.utcnow() + datetime.timedelta(seconds=task_delay_seconds)
        timestamp=timestamp_pb2.Timestamp()
        timestamp.FromDatetime(nextdate)
        task["schedule_time"] = timestamp


    if task_name is not None:
        task["name"]=client.task_path(dep_project, location, queue, task_name)


    # Build and send the task

    send=client.create_task(request={"parent":parent,"task":task})